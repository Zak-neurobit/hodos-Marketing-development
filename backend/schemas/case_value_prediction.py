"""Pydantic schemas for Case Value Prediction and Contingency Fee Optimization API."""

from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field, validator


class PredictionConfidenceLevel(str, Enum):
    """Confidence levels for predictions."""

    EXCELLENT = "excellent"  # >90%
    GOOD = "good"  # 80-90%
    FAIR = "fair"  # 70-80%
    POOR = "poor"  # <70%


class CaseRecommendation(str, Enum):
    """Case acceptance recommendations."""

    ACCEPT = "accept"
    ACCEPT_WITH_CONDITIONS = "accept_with_conditions"
    DECLINE = "decline"
    REFER_OUT = "refer_out"


class RiskCategory(str, Enum):
    """Risk assessment categories."""

    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"
    VERY_HIGH = "very_high"


# Request Models


class CasePredictionRequest(BaseModel):
    """Request for comprehensive case value prediction."""

    firm_id: UUID = Field(..., description="Law firm ID")
    matter_id: UUID = Field(..., description="Matter/case ID to predict")
    additional_factors: Dict[str, Any] | None = Field(
        None,
        description="Additional case-specific factors for enhanced prediction accuracy",
    )
    include_timeline_analysis: bool = Field(
        True,
        description="Include settlement timeline predictions",
    )
    include_risk_assessment: bool = Field(
        True, description="Include comprehensive risk analysis"
    )
    include_fee_optimization: bool = Field(
        True,
        description="Include contingency fee optimization recommendations",
    )
    include_comparable_analysis: bool = Field(
        True, description="Include comparable case analysis and benchmarking"
    )

    class Config:
        schema_extra = {
            "example": {
                "firm_id": "123e4567-e89b-12d3-a456-426614174000",
                "matter_id": "987fcdeb-51a2-43d1-9012-345678901234",
                "additional_factors": {
                    "injury_severity_score": 8,
                    "medical_bills_total": 45000,
                    "lost_wages_amount": 15000,
                    "liability_percentage": 85,
                    "insurance_policy_limits": 250000,
                    "treatment_duration_months": 12,
                    "permanent_disability": False,
                    "surgery_required": True,
                },
                "include_timeline_analysis": True,
                "include_risk_assessment": True,
                "include_fee_optimization": True,
                "include_comparable_analysis": True,
            },
        }


class ContingencyFeeOptimizationRequest(BaseModel):
    """Request for contingency fee structure optimization."""

    firm_id: UUID = Field(..., description="Law firm ID")
    matter_id: UUID = Field(..., description="Matter ID")
    prediction_id: UUID | None = Field(
        None, description="Existing prediction ID (if available)"
    )
    optimization_factors: Optional[Dict[str, Any]] = Field(
        None,
        description="Specific factors for fee optimization",
    )
    client_budget_constraints: Optional[Dict[str, float]] = Field(
        None, description="Client budget or financial constraints"
    )
    market_competition_level: str | None = Field(
        "medium", description="Level of market competition (low/medium/high)"
    )
    include_alternative_structures: bool = Field(
        True,
        description="Include alternative fee structure recommendations",
    )

    class Config:
        schema_extra = {
            "example": {
                "firm_id": "123e4567-e89b-12d3-a456-426614174000",
                "matter_id": "987fcdeb-51a2-43d1-9012-345678901234",
                "optimization_factors": {
                    "case_complexity": "high",
                    "client_financial_status": "good",
                    "referral_potential": 0.8,
                    "marketing_source_cost": 2500,
                },
                "market_competition_level": "high",
                "include_alternative_structures": True,
            },
        }


class SettlementForecastRequest(BaseModel):
    """Request for settlement value and timeline forecasting."""

    firm_id: UUID = Field(..., description="Law firm ID")
    matter_id: UUID = Field(..., description="Matter ID")
    prediction_id: UUID | None = Field(
        None, description="Existing prediction ID (if available)"
    )
    economic_factors: Optional[Dict[str, float]] = Field(
        None,
        description="Current economic factors affecting settlement values",
    )
    insurance_company_info: Optional[Dict[str, Any]] = Field(
        None, description="Insurance company and policy information"
    )
    negotiation_preferences: Dict[str, Any] | None = Field(
        None, description="Client and attorney negotiation preferences"
    )
    include_negotiation_strategy: bool = Field(
        True,
        description="Include negotiation strategy recommendations",
    )

    class Config:
        schema_extra = {
            "example": {
                "firm_id": "123e4567-e89b-12d3-a456-426614174000",
                "matter_id": "987fcdeb-51a2-43d1-9012-345678901234",
                "economic_factors": {
                    "inflation_rate": 0.032,
                    "interest_rate": 0.055,
                    "unemployment_rate": 0.041,
                },
                "insurance_company_info": {
                    "carrier": "state_farm",
                    "policy_limits": 250000,
                    "adjuster_experience": "senior",
                },
                "negotiation_preferences": {
                    "client_urgency": "medium",
                    "settlement_preference": 0.8,
                    "trial_willingness": 0.6,
                },
            },
        }


class RevenueAnalyticsRequest(BaseModel):
    """Request for revenue impact analytics and optimization."""

    firm_id: UUID = Field(..., description="Law firm ID")
    analysis_period: dict[str, date] = Field(
        ..., description="Analysis period with start and end dates"
    )
    practice_areas: Optional[List[str]] = Field(
        None,
        description="Specific practice areas to analyze",
    )
    include_portfolio_analysis: bool = Field(
        True, description="Include case portfolio analysis"
    )
    include_marketing_roi: bool = Field(
        True,
        description="Include marketing ROI analysis",
    )
    include_resource_optimization: bool = Field(
        True, description="Include resource allocation optimization"
    )
    benchmark_against_industry: bool = Field(
        True,
        description="Include industry benchmarking",
    )

    @validator("analysis_period")
    def validate_analysis_period(self, v):
        if "start_date" not in v or "end_date" not in v:
            raise ValueError("analysis_period must include start_date and end_date")
        if v["start_date"] >= v["end_date"]:
            raise ValueError("start_date must be before end_date")
        return v

    class Config:
        schema_extra = {
            "example": {
                "firm_id": "123e4567-e89b-12d3-a456-426614174000",
                "analysis_period": {
                    "start_date": "2024-01-01",
                    "end_date": "2024-12-31",
                },
                "practice_areas": [
                    "personal_injury",
                    "medical_malpractice",
                    "family_law",
                ],
                "include_portfolio_analysis": True,
                "include_marketing_roi": True,
                "include_resource_optimization": True,
                "benchmark_against_industry": True,
            },
        }


class PortfolioOptimizationRequest(BaseModel):
    """Request for case portfolio optimization."""

    firm_id: UUID = Field(..., description="Law firm ID")
    optimization_objectives: list[str] = Field(
        ...,
        description="Optimization objectives (e.g., maximize_roi, minimize_risk, maximize_volume)",
    )
    constraints: Dict[str, Any] | None = Field(
        None,
        description="Optimization constraints (capacity, practice area limits, etc.)",
    )
    time_horizon_months: int = Field(
        12,
        ge=1,
        le=60,
        description="Optimization time horizon in months",
    )
    include_detailed_analysis: bool = Field(
        False, description="Include detailed portfolio report (background task)"
    )
    risk_tolerance: str = Field(
        "moderate",
        description="Risk tolerance level (low/moderate/high)",
    )

    @validator("optimization_objectives")
    def validate_objectives(self, v):
        valid_objectives = [
            "maximize_roi",
            "minimize_risk",
            "maximize_volume",
            "optimize_cash_flow",
            "maximize_profit",
            "diversify_risk",
        ]
        for obj in v:
            if obj not in valid_objectives:
                raise ValueError(f"Invalid objective: {obj}")
        return v

    class Config:
        schema_extra = {
            "example": {
                "firm_id": "123e4567-e89b-12d3-a456-426614174000",
                "optimization_objectives": ["maximize_roi", "minimize_risk"],
                "constraints": {
                    "max_cases_per_attorney": 15,
                    "practice_area_limits": {
                        "personal_injury": 25,
                        "medical_malpractice": 8,
                    },
                    "minimum_case_value": 50000,
                },
                "time_horizon_months": 12,
                "risk_tolerance": "moderate",
            },
        }


# Response Models


class ValuePrediction(BaseModel):
    """Value prediction details."""

    predicted_amount: float = Field(..., description="Predicted monetary value")
    confidence_score: float = Field(
        ...,
        ge=0,
        le=1,
        description="Prediction confidence (0-1)",
    )
    range_low: float = Field(..., description="Lower bound of prediction range")
    range_high: float = Field(..., description="Upper bound of prediction range")


class TimelinePrediction(BaseModel):
    """Timeline prediction details."""

    estimated_settlement_days: int = Field(
        ...,
        description="Estimated days to settlement",
    )
    estimated_trial_days: int = Field(..., description="Estimated days to trial")
    confidence: float = Field(..., ge=0, le=1, description="Timeline confidence")
    optimal_negotiation_window: Dict[str, int] | None = Field(
        None, description="Optimal window for settlement negotiations"
    )


class RiskAssessment(BaseModel):
    """Comprehensive risk assessment."""

    overall_risk_score: float = Field(
        ...,
        ge=1,
        le=10,
        description="Overall risk score (1-10)",
    )
    risk_category: RiskCategory = Field(..., description="Risk category classification")
    win_probability: float = Field(
        ...,
        ge=0,
        le=1,
        description="Probability of favorable outcome",
    )
    settlement_probability: float = Field(
        ..., ge=0, le=1, description="Probability of settlement"
    )
    key_risk_factors: dict[str, Any] = Field(
        ..., description="Key factors contributing to risk"
    )
    risk_mitigation_strategies: Optional[List[str]] = Field(
        None,
        description="Recommended risk mitigation strategies",
    )


class ContingencyFeeOption(BaseModel):
    """Contingency fee structure option."""

    tier_name: str = Field(..., description="Fee tier name")
    contingency_percentage: float = Field(
        ...,
        ge=15,
        le=50,
        description="Contingency fee percentage",
    )
    description: str = Field(..., description="Fee structure description")
    client_benefits: List[str] = Field(..., description="Benefits for client")
    attorney_benefits: list[str] = Field(..., description="Benefits for attorney")
    recommended_for: str = Field(..., description="Recommended case types")


class CasePredictionResponse(BaseModel):
    """Comprehensive case value prediction response."""

    success: bool = Field(..., description="Request success status")
    prediction_id: str = Field(..., description="Unique prediction identifier")
    matter_id: str = Field(..., description="Matter ID")
    firm_id: str = Field(..., description="Firm ID")
    practice_area: str = Field(..., description="Practice area")

    predictions: dict[str, Any] = Field(..., description="Prediction results")
    risk_analysis: Dict[str, Any] = Field(..., description="Risk assessment results")
    fee_optimization: Dict[str, Any] = Field(
        ..., description="Fee optimization recommendations"
    )
    comparable_analysis: dict[str, Any] = Field(
        ..., description="Comparable case analysis"
    )
    strategic_recommendations: List[Dict[str, Any]] = Field(
        ...,
        description="Strategic recommendations for case management",
    )

    model_accuracy: PredictionConfidenceLevel = Field(
        ...,
        description="Model accuracy rating",
    )
    generated_at: str = Field(..., description="Prediction generation timestamp")


class ContingencyFeeOptimizationResponse(BaseModel):
    """Contingency fee optimization response."""

    success: bool = Field(..., description="Request success status")
    matter_id: str = Field(..., description="Matter ID")

    current_fee_percentage: float = Field(
        ...,
        description="Current contingency fee percentage",
    )
    recommended_fee_percentage: float = Field(
        ..., description="Recommended optimal fee percentage"
    )
    optimization_rationale: str = Field(
        ...,
        description="Rationale for fee recommendation",
    )

    tiered_fee_options: List[ContingencyFeeOption] = Field(
        ...,
        description="Tiered fee structure options",
    )

    expected_attorney_fees: float = Field(..., description="Expected attorney fees")
    expected_roi: float = Field(..., description="Expected return on investment")
    client_acceptance_probability: float = Field(
        ...,
        ge=0,
        le=1,
        description="Probability of client accepting recommended fee",
    )

    market_comparison: Dict[str, Any] = Field(..., description="Market rate comparison")
    roi_scenarios: list[Dict[str, Any]] = Field(
        ..., description="ROI scenarios and projections"
    )
    negotiation_strategy: Dict[str, Any] = Field(
        ...,
        description="Fee negotiation strategy",
    )
    alternative_structures: List[Dict[str, Any]] = Field(
        ..., description="Alternative fee structure options"
    )

    confidence_score: float = Field(
        ...,
        ge=0,
        le=1,
        description="Optimization confidence",
    )
    generated_at: str = Field(..., description="Generation timestamp")


class SettlementForecastResponse(BaseModel):
    """Settlement forecasting response."""

    success: bool = Field(..., description="Request success status")
    matter_id: str = Field(..., description="Matter ID")

    settlement_predictions: dict[str, Any] = Field(
        ..., description="Settlement value predictions"
    )
    timeline_analysis: Dict[str, Any] = Field(
        ...,
        description="Timeline analysis and predictions",
    )
    negotiation_strategy: Dict[str, Any] = Field(
        ..., description="Recommended negotiation strategy"
    )
    insurance_analysis: dict[str, Any] = Field(
        ..., description="Insurance company analysis"
    )
    economic_factors_impact: Dict[str, Any] = Field(
        ...,
        description="Economic factors impact analysis",
    )
    comparable_settlements: Dict[str, Any] = Field(
        ..., description="Comparable settlement analysis"
    )
    confidence_intervals: dict[str, Any] = Field(
        ..., description="Statistical confidence intervals"
    )
    optimal_settlement_window: Dict[str, Any] = Field(
        ...,
        description="Optimal settlement timing",
    )
    risk_adjusted_forecasts: Dict[str, Any] = Field(
        ..., description="Risk-adjusted forecasts"
    )

    generated_at: str = Field(..., description="Generation timestamp")


class RevenueAnalyticsResponse(BaseModel):
    """Revenue analytics and impact analysis response."""

    success: bool = Field(..., description="Request success status")
    firm_id: str = Field(..., description="Firm ID")
    analysis_period: dict[str, date] = Field(..., description="Analysis period")

    revenue_projections: Dict[str, Any] = Field(
        ..., description="Revenue projections and forecasts"
    )
    profitability_analysis: dict[str, Any] = Field(
        ..., description="Profitability analysis by various dimensions"
    )
    practice_area_performance: Dict[str, Any] = Field(
        ...,
        description="Performance by practice area",
    )
    case_acceptance_recommendations: Dict[str, Any] = Field(
        ..., description="Case acceptance criteria recommendations"
    )
    resource_allocation_optimization: dict[str, Any] = Field(
        ..., description="Resource allocation optimization recommendations"
    )
    marketing_roi_analysis: Dict[str, Any] = Field(
        ...,
        description="Marketing ROI analysis",
    )
    client_lifetime_value_analysis: Dict[str, Any] = Field(
        ..., description="Client lifetime value analysis"
    )
    portfolio_optimization_recommendations: dict[str, Any] = Field(
        ..., description="Portfolio optimization recommendations"
    )
    risk_adjusted_returns: Dict[str, Any] = Field(
        ...,
        description="Risk-adjusted return analysis",
    )
    competitive_positioning: Dict[str, Any] = Field(
        ..., description="Competitive positioning analysis"
    )

    generated_at: str = Field(..., description="Generation timestamp")


class PortfolioOptimizationResponse(BaseModel):
    """Portfolio optimization response."""

    success: bool = Field(..., description="Request success status")
    firm_id: str = Field(..., description="Firm ID")
    optimization_id: str = Field(..., description="Unique optimization identifier")

    current_portfolio_analysis: dict[str, Any] = Field(
        ..., description="Current portfolio analysis"
    )
    optimized_portfolio_recommendations: Dict[str, Any] = Field(
        ...,
        description="Optimized portfolio recommendations",
    )
    case_acceptance_criteria: Dict[str, Any] = Field(
        ..., description="Optimized case acceptance criteria"
    )
    resource_allocation_plan: dict[str, Any] = Field(
        ..., description="Resource allocation plan"
    )
    expected_revenue_impact: Dict[str, Any] = Field(
        ...,
        description="Expected revenue impact",
    )
    risk_diversification_analysis: Dict[str, Any] = Field(
        ..., description="Risk diversification analysis"
    )
    timeline_optimization: dict[str, Any] = Field(
        ..., description="Timeline optimization recommendations"
    )
    capacity_planning: Dict[str, Any] = Field(
        ...,
        description="Capacity planning recommendations",
    )
    implementation_roadmap: Dict[str, Any] = Field(
        ..., description="Implementation roadmap"
    )
    performance_metrics: dict[str, Any] = Field(
        ..., description="Performance tracking metrics"
    )

    generated_at: str = Field(..., description="Generation timestamp")


class CaseAcceptanceRecommendation(BaseModel):
    """Case acceptance recommendation response."""

    matter_id: str = Field(..., description="Matter ID")
    recommendation: CaseRecommendation = Field(
        ...,
        description="Acceptance recommendation",
    )
    confidence_score: float = Field(
        ..., ge=0, le=1, description="Recommendation confidence"
    )

    predicted_profitability: dict[str, Any] = Field(
        ..., description="Predicted profitability metrics"
    )
    risk_assessment: Dict[str, Any] = Field(..., description="Risk assessment summary")
    resource_requirements: dict[str, Any] = Field(..., description="Required resources")
    strategic_fit_score: float = Field(
        ..., ge=1, le=10, description="Strategic fit score"
    )
    client_quality_assessment: dict[str, Any] = Field(
        ..., description="Client quality assessment"
    )
    competitive_factors: Dict[str, Any] = Field(
        ...,
        description="Competitive factors analysis",
    )
    decision_factors: List[str] = Field(..., description="Key decision factors")
    alternative_recommendations: List[Dict[str, Any]] = Field(
        ...,
        description="Alternative recommendations",
    )

    generated_at: str = Field(..., description="Generation timestamp")


class MarketingSpendOptimization(BaseModel):
    """Marketing spend optimization response."""

    firm_id: str = Field(..., description="Firm ID")

    current_marketing_analysis: dict[str, Any] = Field(
        ..., description="Current marketing analysis"
    )
    optimized_budget_allocation: Dict[str, float] = Field(
        ...,
        description="Optimized budget allocation",
    )
    roi_projections: Dict[str, Any] = Field(..., description="ROI projections")
    channel_performance_analysis: Dict[str, Any] = Field(
        ...,
        description="Channel performance analysis",
    )
    practice_area_opportunities: Dict[str, Any] = Field(
        ..., description="Practice area opportunities"
    )
    geographic_expansion_recommendations: list[Dict[str, Any]] = Field(
        ..., description="Geographic expansion recommendations"
    )
    seasonal_optimization_strategy: Dict[str, Any] = Field(
        ...,
        description="Seasonal optimization strategy",
    )
    competitive_intelligence: Dict[str, Any] = Field(
        ..., description="Competitive intelligence"
    )
    implementation_timeline: dict[str, str] = Field(
        ..., description="Implementation timeline"
    )
    performance_tracking_metrics: List[str] = Field(
        ...,
        description="Performance tracking metrics",
    )

    generated_at: str = Field(..., description="Generation timestamp")


# Additional utility models


class PredictionAccuracyMetrics(BaseModel):
    """Model for tracking prediction accuracy."""

    total_predictions: int = Field(..., description="Total number of predictions made")
    predictions_with_outcomes: int = Field(
        ...,
        description="Predictions with actual outcomes",
    )
    overall_accuracy: Optional[float] = Field(
        None, description="Overall prediction accuracy"
    )
    accuracy_by_practice_area: dict[str, float] = Field(
        ..., description="Accuracy by practice area"
    )
    accuracy_by_confidence_level: Dict[str, float] = Field(
        ...,
        description="Accuracy by confidence level",
    )
    model_performance_trends: List[Dict[str, Any]] = Field(
        ..., description="Performance trends over time"
    )


class CaseOutcomeUpdate(BaseModel):
    """Model for updating case outcomes."""

    settlement_value: float | None = Field(None, description="Actual settlement value")
    judgment_value: Optional[float] = Field(None, description="Actual judgment value")
    timeline_days: int | None = Field(None, description="Actual timeline in days")
    case_outcome: str = Field(..., description="Final case outcome")
    attorney_fees_collected: Optional[float] = Field(
        None, description="Attorney fees collected"
    )
    case_costs: float | None = Field(None, description="Total case costs")
    client_satisfaction_score: Optional[int] = Field(
        None, ge=1, le=10, description="Client satisfaction"
    )
    lessons_learned: List[str] | None = Field(
        None, description="Lessons learned from case"
    )

    class Config:
        schema_extra = {
            "example": {
                "settlement_value": 125000.00,
                "timeline_days": 387,
                "case_outcome": "settled",
                "attorney_fees_collected": 41666.67,
                "case_costs": 8750.00,
                "client_satisfaction_score": 9,
                "lessons_learned": [
                    "Earlier mediation could have accelerated resolution",
                    "Medical records were key to achieving higher settlement",
                ],
            },
        }


class BulkPredictionRequest(BaseModel):
    """Request for bulk case value predictions."""

    firm_id: UUID = Field(..., description="Law firm ID")
    matter_ids: list[UUID] = Field(
        ..., min_items=1, max_items=100, description="List of matter IDs"
    )
    prediction_options: Dict[str, bool] = Field(
        default_factory=lambda: {
            "include_timeline_analysis": True,
            "include_risk_assessment": True,
            "include_fee_optimization": True,
            "include_comparable_analysis": False,
        },
        description="Prediction options for all cases",
    )
    priority_level: str = Field(
        "normal",
        description="Processing priority (low/normal/high)",
    )

    @validator("matter_ids")
    def validate_matter_ids(self, v):
        if len(set(v)) != len(v):
            raise ValueError("Duplicate matter IDs are not allowed")
        return v


class BulkPredictionResponse(BaseModel):
    """Response for bulk case value predictions."""

    success: bool = Field(..., description="Request success status")
    firm_id: str = Field(..., description="Firm ID")
    bulk_prediction_id: str = Field(..., description="Bulk prediction identifier")

    total_cases: int = Field(..., description="Total cases processed")
    successful_predictions: int = Field(..., description="Successful predictions")
    failed_predictions: int = Field(..., description="Failed predictions")

    predictions: list[CasePredictionResponse] = Field(
        ..., description="Individual predictions"
    )
    summary_analytics: Dict[str, Any] = Field(
        ...,
        description="Summary analytics across all cases",
    )
    processing_time_seconds: float = Field(..., description="Total processing time")

    generated_at: str = Field(..., description="Generation timestamp")
