"""Law Firm Analytics Dashboard API for HODOS Platform.

Provides comprehensive predictive analytics dashboards specifically designed
for law firms with legal industry metrics and insights.
"""

import logging
from datetime import UTC, datetime, timedelta
from typing import Any, ClassVar
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from api.auth import get_current_user
from core.cache import cache_endpoint
from core.database import get_db
from core.security_middleware import require_permissions
from models.user import User
from services.enhanced_predictive_analytics_service import (
    EnhancedPredictiveAnalyticsService,
)
from services.explainable_ai_service import ExplainableAIService

router = APIRouter(prefix="/law-firm-analytics", tags=["law_firm_analytics"])
logger = logging.getLogger(__name__)


# Response Models
class LawFirmDashboardOverview(BaseModel):
    """Main law firm dashboard overview data."""

    firm_id: UUID
    firm_name: str
    dashboard_period: str
    last_updated: datetime

    # Key Performance Indicators
    total_active_cases: int
    total_case_value: float
    average_case_value: float
    case_completion_rate: float
    client_satisfaction_score: float

    # Predictive Analytics Summary
    predictions_generated: int
    prediction_accuracy: float
    model_confidence_average: float

    # Case Value Insights
    high_value_cases: int
    settlement_probability_average: float
    win_probability_average: float

    # Client Journey Metrics
    client_lifetime_value_average: float
    client_retention_rate: float
    referral_rate: float

    # Campaign Performance
    marketing_roi: float
    cost_per_case: float
    lead_conversion_rate: float

    # Resource Efficiency
    attorney_utilization_rate: float
    billable_hours_ratio: float
    case_load_balance_score: float

    class Config:
        json_encoders = {UUID: str, datetime: lambda v: v.isoformat()}


class CaseValueAnalytics(BaseModel):
    """Case value analytics and predictions."""

    practice_area_breakdown: dict[str, Any]
    value_distribution: dict[str, Any]
    settlement_vs_trial_analysis: dict[str, Any]
    timeline_predictions: dict[str, Any]
    risk_assessment_summary: dict[str, Any]
    top_performing_factors: list[dict[str, Any]]
    jurisdiction_analysis: dict[str, Any]


class ClientJourneyAnalytics(BaseModel):
    """Client journey and lifetime value analytics."""

    lifecycle_stages: dict[str, Any]
    retention_analysis: dict[str, Any]
    lifetime_value_segments: dict[str, Any]
    communication_effectiveness: dict[str, Any]
    satisfaction_trends: dict[str, Any]
    referral_network_analysis: dict[str, Any]
    intervention_success_rates: dict[str, Any]


class MarketIntelligence(BaseModel):
    """Market intelligence and competitive analysis."""

    market_trends: dict[str, Any]
    competitive_positioning: dict[str, Any]
    opportunity_analysis: dict[str, Any]
    threat_assessment: dict[str, Any]
    growth_recommendations: list[dict[str, Any]]
    market_share_analysis: dict[str, Any]


class ResourceOptimizationInsights(BaseModel):
    """Resource allocation and optimization insights."""

    current_efficiency_metrics: dict[str, Any]
    optimization_opportunities: list[dict[str, Any]]
    capacity_planning: dict[str, Any]
    financial_projections: dict[str, Any]
    implementation_roadmap: dict[str, Any]


class PredictionPerformanceMetrics(BaseModel):
    """Prediction model performance metrics."""

    model_accuracy_scores: dict[str, float]
    prediction_confidence_levels: dict[str, float]
    feature_importance_rankings: dict[str, list[dict[str, Any]]]
    model_drift_indicators: dict[str, float]
    training_data_quality: dict[str, float]
    next_retrain_schedule: dict[str, datetime]

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}


# API Endpoints


@router.get("/dashboard/overview", response_model=LawFirmDashboardOverview)
@require_permissions(["analytics:read", "firm_management:read"])
@cache_endpoint(ttl=300, vary_by=["user", "query"])  # Cache for 5 minutes
async def get_law_firm_dashboard_overview(
    firm_id: UUID,
    period: str = Query("30d", regex="^(7d|30d|90d|1y)$"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get comprehensive law firm dashboard overview."""
    # Validate firm access
    if not await _validate_firm_access(firm_id, current_user, db):
        raise HTTPException(status_code=403, detail="Access denied to firm")

    try:
        service = EnhancedPredictiveAnalyticsService(db)

        # Get comprehensive dashboard data
        dashboard_data = await service.get_firm_analytics_dashboard(firm_id)

        # Calculate period-specific metrics
        end_date = datetime.now(UTC)
        period_days = {"7d": 7, "30d": 30, "90d": 90, "1y": 365}[period]
        start_date = end_date - timedelta(days=period_days)

        # Get firm-specific metrics
        firm_metrics = await _calculate_firm_metrics(firm_id, start_date, end_date, db)

        return LawFirmDashboardOverview(
            firm_id=firm_id,
            firm_name=firm_metrics.get("firm_name", "Law Firm"),
            dashboard_period=period,
            last_updated=dashboard_data["last_updated"],
            # KPIs
            total_active_cases=firm_metrics.get("active_cases", 0),
            total_case_value=firm_metrics.get("total_case_value", 0.0),
            average_case_value=firm_metrics.get("avg_case_value", 0.0),
            case_completion_rate=firm_metrics.get("completion_rate", 0.0),
            client_satisfaction_score=firm_metrics.get("satisfaction_score", 0.0),
            # Predictions
            predictions_generated=dashboard_data["dashboard_data"][
                "prediction_summary"
            ]["total_predictions"],
            prediction_accuracy=dashboard_data["model_performance"]["average_accuracy"],
            model_confidence_average=dashboard_data["model_performance"][
                "average_confidence"
            ],
            # Case insights
            high_value_cases=firm_metrics.get("high_value_cases", 0),
            settlement_probability_average=firm_metrics.get("settlement_prob_avg", 0.0),
            win_probability_average=firm_metrics.get("win_prob_avg", 0.0),
            # Client journey
            client_lifetime_value_average=firm_metrics.get("ltv_avg", 0.0),
            client_retention_rate=firm_metrics.get("retention_rate", 0.0),
            referral_rate=firm_metrics.get("referral_rate", 0.0),
            # Campaign performance
            marketing_roi=firm_metrics.get("marketing_roi", 0.0),
            cost_per_case=firm_metrics.get("cost_per_case", 0.0),
            lead_conversion_rate=firm_metrics.get("conversion_rate", 0.0),
            # Resource efficiency
            attorney_utilization_rate=firm_metrics.get("utilization_rate", 0.0),
            billable_hours_ratio=firm_metrics.get("billable_ratio", 0.0),
            case_load_balance_score=firm_metrics.get("balance_score", 0.0),
        )

    except Exception as e:
        logger.error(f"Error generating dashboard overview: {e}")
        raise HTTPException(
            status_code=500, detail=f"Dashboard generation failed: {e!s}"
        )


@router.get("/analytics/case-value", response_model=CaseValueAnalytics)
@require_permissions(["analytics:read", "matters:read"])
@cache_endpoint(ttl=600, vary_by=["user", "query"])  # Cache for 10 minutes
async def get_case_value_analytics(
    firm_id: UUID,
    practice_area: str | None = Query(None),
    period: str = Query("90d", regex="^(30d|90d|1y|all)$"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get detailed case value analytics and predictions."""
    if not await _validate_firm_access(firm_id, current_user, db):
        raise HTTPException(status_code=403, detail="Access denied to firm")

    try:
        service = EnhancedPredictiveAnalyticsService(db)

        # Get case value analytics
        analytics_data = await _get_case_value_analytics(
            firm_id,
            practice_area,
            period,
            service,
            db,
        )

        return CaseValueAnalytics(
            practice_area_breakdown=analytics_data["practice_area_breakdown"],
            value_distribution=analytics_data["value_distribution"],
            settlement_vs_trial_analysis=analytics_data["settlement_analysis"],
            timeline_predictions=analytics_data["timeline_predictions"],
            risk_assessment_summary=analytics_data["risk_assessment"],
            top_performing_factors=analytics_data["top_factors"],
            jurisdiction_analysis=analytics_data["jurisdiction_analysis"],
        )

    except Exception as e:
        logger.error(f"Error generating case value analytics: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/analytics/client-journey", response_model=ClientJourneyAnalytics)
@require_permissions(["analytics:read", "clients:read"])
@cache_endpoint(ttl=900, vary_by=["user", "query"])  # Cache for 15 minutes
async def get_client_journey_analytics(
    firm_id: UUID,
    segment: str | None = Query(None),
    period: str = Query("1y", regex="^(90d|1y|2y|all)$"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get comprehensive client journey analytics."""
    if not await _validate_firm_access(firm_id, current_user, db):
        raise HTTPException(status_code=403, detail="Access denied to firm")

    try:
        service = EnhancedPredictiveAnalyticsService(db)

        # Get client journey analytics
        journey_data = await _get_client_journey_analytics(
            firm_id,
            segment,
            period,
            service,
            db,
        )

        return ClientJourneyAnalytics(
            lifecycle_stages=journey_data["lifecycle_stages"],
            retention_analysis=journey_data["retention_analysis"],
            lifetime_value_segments=journey_data["ltv_segments"],
            communication_effectiveness=journey_data["communication_effectiveness"],
            satisfaction_trends=journey_data["satisfaction_trends"],
            referral_network_analysis=journey_data["referral_analysis"],
            intervention_success_rates=journey_data["intervention_success"],
        )

    except Exception as e:
        logger.error(f"Error generating client journey analytics: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/analytics/market-intelligence", response_model=MarketIntelligence)
@require_permissions(["analytics:read", "market_intelligence:read"])
@cache_endpoint(ttl=3600, vary_by=["user", "query"])  # Cache for 1 hour
async def get_market_intelligence(
    firm_id: UUID,
    geographic_scope: list[str] = Query([]),
    practice_areas: list[str] = Query([]),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get market intelligence and competitive analysis."""
    if not await _validate_firm_access(firm_id, current_user, db):
        raise HTTPException(status_code=403, detail="Access denied to firm")

    try:
        service = EnhancedPredictiveAnalyticsService(db)

        # Get market intelligence
        if not geographic_scope:
            geographic_scope = await _get_firm_locations(firm_id, db)
        if not practice_areas:
            practice_areas = await _get_firm_practice_areas(firm_id, db)

        intelligence_result = await service.analyze_market_intelligence(
            firm_id,
            geographic_scope,
            practice_areas,
        )

        return MarketIntelligence(
            market_trends=intelligence_result["market_overview"],
            competitive_positioning=intelligence_result["competitive_landscape"],
            opportunity_analysis=intelligence_result["opportunities"],
            threat_assessment=intelligence_result["threats"],
            growth_recommendations=intelligence_result["strategic_recommendations"],
            market_share_analysis=intelligence_result.get("market_share", {}),
        )

    except Exception as e:
        logger.error(f"Error generating market intelligence: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get(
    "/analytics/resource-optimization",
    response_model=ResourceOptimizationInsights,
)
@require_permissions(["analytics:read", "firm_management:read"])
@cache_endpoint(ttl=1800, vary_by=["user", "query"])  # Cache for 30 minutes
async def get_resource_optimization_insights(
    firm_id: UUID,
    optimization_strategy: str = Query("maximize_roi"),
    time_horizon_days: int = Query(90, ge=30, le=365),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get resource allocation optimization insights."""
    if not await _validate_firm_management_access(firm_id, current_user, db):
        raise HTTPException(
            status_code=403,
            detail="Access denied - firm management permissions required",
        )

    try:
        service = EnhancedPredictiveAnalyticsService(db)

        # Get resource optimization
        optimization_result = await service.optimize_resource_allocation(
            firm_id,
            optimization_strategy,
            time_horizon_days,
        )

        return ResourceOptimizationInsights(
            current_efficiency_metrics={
                "efficiency_score": optimization_result["current_efficiency_score"],
                "utilization_rates": optimization_result["resource_recommendations"],
            },
            optimization_opportunities=await _format_optimization_opportunities(
                optimization_result["resource_recommendations"],
            ),
            capacity_planning=optimization_result["capacity_planning"],
            financial_projections=optimization_result["financial_impact"],
            implementation_roadmap=optimization_result["implementation_plan"],
        )

    except Exception as e:
        logger.error(f"Error generating resource optimization insights: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/model-performance", response_model=PredictionPerformanceMetrics)
@require_permissions(["analytics:read", "system_admin"])
@cache_endpoint(ttl=1800, vary_by=["user"])  # Cache for 30 minutes
async def get_model_performance_metrics(
    firm_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get detailed model performance metrics and monitoring data."""
    if not await _validate_firm_access(firm_id, current_user, db):
        raise HTTPException(status_code=403, detail="Access denied to firm")

    try:
        service = EnhancedPredictiveAnalyticsService(db)

        # Get model performance data
        performance_data = await _get_model_performance_data(firm_id, service, db)

        return PredictionPerformanceMetrics(
            model_accuracy_scores=performance_data["accuracy_scores"],
            prediction_confidence_levels=performance_data["confidence_levels"],
            feature_importance_rankings=performance_data["feature_importance"],
            model_drift_indicators=performance_data["drift_indicators"],
            training_data_quality=performance_data["data_quality"],
            next_retrain_schedule=performance_data["retrain_schedule"],
        )

    except Exception as e:
        logger.error(f"Error getting model performance metrics: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/insights/recommendations")
@require_permissions(["analytics:read"])
@cache_endpoint(ttl=1800, vary_by=["user"])  # Cache for 30 minutes
async def get_actionable_insights_and_recommendations(
    firm_id: UUID,
    focus_area: str | None = Query(None),
    priority_level: str = Query("all", regex="^(high|medium|low|all)$"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get actionable insights and recommendations based on analytics."""
    if not await _validate_firm_access(firm_id, current_user, db):
        raise HTTPException(status_code=403, detail="Access denied to firm")

    try:
        service = EnhancedPredictiveAnalyticsService(db)
        explainable_ai = ExplainableAIService(db)

        # Generate comprehensive insights
        insights = await _generate_actionable_insights(
            firm_id,
            focus_area,
            priority_level,
            service,
            explainable_ai,
            db,
        )

        return {
            "firm_id": str(firm_id),
            "generated_at": datetime.now(UTC).isoformat(),
            "insights": insights["insights"],
            "recommendations": insights["recommendations"],
            "priority_actions": insights["priority_actions"],
            "implementation_timeline": insights["timeline"],
            "expected_impact": insights["impact_projections"],
        }

    except Exception as e:
        logger.error(f"Error generating insights and recommendations: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Helper Functions


async def _validate_firm_access(firm_id: UUID, user: User, db: AsyncSession) -> bool:
    """Validate user access to firm."""
    # Implementation would check user permissions for firm
    return True  # Simplified for now


async def _validate_firm_management_access(
    firm_id: UUID,
    user: User,
    db: AsyncSession,
) -> bool:
    """Validate user management access to firm."""
    # Implementation would check management permissions
    return True  # Simplified for now


async def _calculate_firm_metrics(
    firm_id: UUID,
    start_date: datetime,
    end_date: datetime,
    db: AsyncSession,
) -> dict[str, Any]:
    """Calculate comprehensive firm metrics for dashboard."""
    # This would query database for actual metrics
    # Placeholder implementation
    return {
        "firm_name": "Example Law Firm",
        "active_cases": 150,
        "total_case_value": 15000000.0,
        "avg_case_value": 125000.0,
        "completion_rate": 0.85,
        "satisfaction_score": 4.2,
        "high_value_cases": 25,
        "settlement_prob_avg": 0.75,
        "win_prob_avg": 0.68,
        "ltv_avg": 250000.0,
        "retention_rate": 0.82,
        "referral_rate": 0.35,
        "marketing_roi": 3.2,
        "cost_per_case": 5000.0,
        "conversion_rate": 0.15,
        "utilization_rate": 0.78,
        "billable_ratio": 0.72,
        "balance_score": 8.5,
    }


async def _get_case_value_analytics(
    firm_id: UUID,
    practice_area: str | None,
    period: str,
    service: EnhancedPredictiveAnalyticsService,
    db: AsyncSession,
) -> dict[str, Any]:
    """Get detailed case value analytics."""
    # Placeholder implementation
    return {
        "practice_area_breakdown": {
            "personal_injury": 0.4,
            "corporate": 0.3,
            "family": 0.3,
        },
        "value_distribution": {"low": 0.3, "medium": 0.5, "high": 0.2},
        "settlement_analysis": {"settlement_rate": 0.75, "avg_settlement": 125000},
        "timeline_predictions": {"avg_settlement_days": 180, "avg_trial_days": 540},
        "risk_assessment": {"avg_risk_score": 4.2, "high_risk_cases": 15},
        "top_factors": ["practice_area", "attorney_experience", "case_complexity"],
        "jurisdiction_analysis": {"favorability_score": 0.65},
    }


async def _get_client_journey_analytics(
    firm_id: UUID,
    segment: str | None,
    period: str,
    service: EnhancedPredictiveAnalyticsService,
    db: AsyncSession,
) -> dict[str, Any]:
    """Get client journey analytics."""
    # Placeholder implementation
    return {
        "lifecycle_stages": {"new": 0.3, "active": 0.5, "retention": 0.2},
        "retention_analysis": {"retention_rate": 0.82, "churn_rate": 0.18},
        "ltv_segments": {"high": 0.2, "medium": 0.5, "low": 0.3},
        "communication_effectiveness": {"email": 0.75, "phone": 0.85, "sms": 0.65},
        "satisfaction_trends": {"current": 4.2, "trend": "increasing"},
        "referral_analysis": {"referral_rate": 0.35, "referral_value": 85000},
        "intervention_success": {"retention": 0.78, "upsell": 0.25},
    }


async def _format_optimization_opportunities(
    recommendations: dict[str, Any],
) -> list[dict[str, Any]]:
    """Format optimization opportunities for display."""
    return [
        {
            "area": "Attorney Allocation",
            "opportunity": "Rebalance case loads for 15% efficiency gain",
            "impact": "high",
            "effort": "medium",
        },
        {
            "area": "Marketing Budget",
            "opportunity": "Shift 20% budget to higher-performing channels",
            "impact": "high",
            "effort": "low",
        },
    ]


async def _get_model_performance_data(
    firm_id: UUID,
    service: EnhancedPredictiveAnalyticsService,
    db: AsyncSession,
) -> dict[str, Any]:
    """Get model performance data."""
    # Placeholder implementation
    return {
        "accuracy_scores": {
            "case_value": 0.85,
            "campaign_roi": 0.78,
            "client_journey": 0.82,
        },
        "confidence_levels": {
            "case_value": 0.75,
            "campaign_roi": 0.70,
            "client_journey": 0.80,
        },
        "feature_importance": {
            "case_value": [
                {"feature": "practice_area", "importance": 0.25},
                {"feature": "attorney_experience", "importance": 0.20},
            ],
        },
        "drift_indicators": {
            "case_value": 0.05,
            "campaign_roi": 0.03,
            "client_journey": 0.02,
        },
        "data_quality": {"completeness": 0.92, "consistency": 0.88, "accuracy": 0.90},
        "retrain_schedule": {
            "case_value": datetime.now(UTC) + timedelta(days=15),
            "campaign_roi": datetime.now(UTC) + timedelta(days=30),
        },
    }


async def _generate_actionable_insights(
    firm_id: UUID,
    focus_area: str | None,
    priority_level: str,
    service: EnhancedPredictiveAnalyticsService,
    explainable_ai: ExplainableAIService,
    db: AsyncSession,
) -> dict[str, Any]:
    """Generate actionable insights and recommendations."""
    # Placeholder implementation
    return {
        "insights": [
            "High-value cases show 25% higher settlement rates with experienced attorneys",
            "Client retention improves 15% with proactive communication strategies",
            "Marketing ROI increases 30% when focusing on referral channels",
        ],
        "recommendations": [
            {
                "category": "Case Management",
                "recommendation": "Assign experienced attorneys to high-value cases",
                "priority": "high",
                "expected_impact": "25% increase in settlement values",
            },
            {
                "category": "Client Relations",
                "recommendation": "Implement automated follow-up system",
                "priority": "medium",
                "expected_impact": "15% improvement in retention",
            },
        ],
        "priority_actions": [
            "Review high-value case assignments",
            "Implement client communication automation",
            "Optimize marketing budget allocation",
        ],
        "timeline": {
            "immediate": ["Review case assignments"],
            "30_days": ["Implement communication system"],
            "90_days": ["Complete marketing optimization"],
        },
        "impact_projections": {
            "revenue_increase": 0.18,
            "efficiency_gain": 0.22,
            "cost_reduction": 0.15,
        },
    }


async def _get_firm_locations(firm_id: UUID, db: AsyncSession) -> list[str]:
    """Get firm geographic locations."""
    # Would query database for firm locations
    return ["New York", "Los Angeles", "Chicago"]


async def _get_firm_practice_areas(firm_id: UUID, db: AsyncSession) -> list[str]:
    """Get firm practice areas."""
    # Would query database for firm practice areas
    return ["personal_injury", "corporate", "family_law"]


# Export
__all__ = ["router"]
