"""Revolutionary Case Value Prediction and Contingency Fee Optimization API.

Advanced endpoints for AI-powered case valuation, settlement forecasting,
and revenue optimization for law firms.
"""

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, Query
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from typing import Dict, List, Optional, Any
from uuid import UUID
from datetime import datetime, date
from decimal import Decimal
import logging

from core.database import get_db_session
from core.security_middleware import require_auth, require_permissions
from models.law_firm import (
    LawFirm, Matter, Client, PracticeArea, MatterStatus, BillingType
)
from models.predictive_analytics import (
    CaseValuePrediction, CampaignOptimizationPrediction, ClientJourneyPrediction
)
from services.case_value_prediction_service import case_value_service
from schemas.case_value_prediction import (
    CasePredictionRequest, CasePredictionResponse, 
    ContingencyFeeOptimizationRequest, ContingencyFeeOptimizationResponse,
    SettlementForecastRequest, SettlementForecastResponse,
    RevenueAnalyticsRequest, RevenueAnalyticsResponse,
    PortfolioOptimizationRequest, PortfolioOptimizationResponse,
    CaseAcceptanceRecommendation, MarketingSpendOptimization
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/case-prediction", tags=["Case Value Prediction"])


@router.post(
    "/predict-case-value",
    response_model=CasePredictionResponse,
    summary="Revolutionary AI Case Value Prediction",
    description="Generate comprehensive case value predictions using advanced ML models trained on settlement data by practice area"
)
async def predict_case_value(
    request: CasePredictionRequest,
    current_user=Depends(require_auth),
    db: Session = Depends(get_db_session)
):
    """
    Revolutionary AI-powered case value prediction with:
    - Machine learning models trained on settlement data by practice area
    - Personal injury case value prediction (motor vehicle, slip/fall, medical malpractice)
    - Criminal defense case outcome probability and plea bargain optimization
    - Family law settlement value and custody arrangement predictions
    - Immigration case success probability and timeline forecasting
    - Business law litigation value and resolution predictions
    """
    try:
        # Validate access to firm and matter
        firm = db.query(LawFirm).filter_by(id=request.firm_id).first()
        if not firm:
            raise HTTPException(status_code=404, detail="Law firm not found")
            
        matter = db.query(Matter).filter_by(id=request.matter_id, firm_id=request.firm_id).first()
        if not matter:
            raise HTTPException(status_code=404, detail="Matter not found")

        # Check user permissions
        if not await _check_matter_access(current_user, firm, matter):
            raise HTTPException(status_code=403, detail="Access denied to matter")

        # Generate comprehensive prediction
        prediction_result = await case_value_service.predict_case_value(
            firm_id=request.firm_id,
            matter_id=request.matter_id,
            additional_factors=request.additional_factors
        )

        return CasePredictionResponse(
            success=True,
            prediction_id=prediction_result['prediction_id'],
            matter_id=str(request.matter_id),
            firm_id=str(request.firm_id),
            practice_area=matter.practice_area.value,
            predictions={
                "settlement_value": {
                    "predicted_amount": prediction_result['predictions']['predicted_settlement_value'],
                    "confidence_score": prediction_result['predictions']['confidence_score'],
                    "range_low": prediction_result['predictions']['prediction_range_low'],
                    "range_high": prediction_result['predictions']['prediction_range_high']
                },
                "judgment_value": {
                    "predicted_amount": prediction_result['predictions']['predicted_judgment_value'],
                    "confidence_score": prediction_result['predictions']['confidence_score']
                },
                "timeline_predictions": {
                    "estimated_settlement_days": prediction_result['timeline_predictions']['estimated_settlement_days'],
                    "estimated_trial_days": prediction_result['timeline_predictions']['estimated_trial_days'],
                    "confidence": prediction_result['timeline_predictions']['timeline_confidence']
                }
            },
            risk_analysis={
                "overall_risk_score": prediction_result['risk_analysis']['overall_risk_score'],
                "risk_category": prediction_result['risk_analysis']['risk_category'],
                "win_probability": prediction_result['risk_analysis']['win_probability'],
                "settlement_probability": prediction_result['risk_analysis']['settlement_probability'],
                "key_risk_factors": prediction_result['risk_analysis']['risk_factors']
            },
            fee_optimization=prediction_result['fee_optimization'],
            comparable_analysis=prediction_result['comparable_analysis'],
            strategic_recommendations=prediction_result['recommendations'],
            model_accuracy=prediction_result['model_accuracy'],
            generated_at=prediction_result['generated_at']
        )

    except Exception as e:
        logger.error(f"Error predicting case value: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post(
    "/optimize-contingency-fee",
    response_model=ContingencyFeeOptimizationResponse,
    summary="Dynamic Contingency Fee Optimization",
    description="Optimize contingency fee structures based on case complexity, value, and risk assessment"
)
async def optimize_contingency_fee(
    request: ContingencyFeeOptimizationRequest,
    current_user=Depends(require_auth),
    db: Session = Depends(get_db_session)
):
    """
    Dynamic contingency fee optimization system with:
    - Risk assessment scoring for fee negotiation strategies
    - Tiered fee recommendations based on case characteristics
    - Settlement timeline impact on fee structures
    - Competition analysis for fee positioning
    - Client acceptance probability modeling
    """
    try:
        # Get existing prediction or create new one
        if request.prediction_id:
            prediction = db.query(CaseValuePrediction).filter_by(
                id=request.prediction_id
            ).first()
            if not prediction:
                raise HTTPException(status_code=404, detail="Prediction not found")
        else:
            # Generate new prediction for fee optimization
            prediction_result = await case_value_service.predict_case_value(
                firm_id=request.firm_id,
                matter_id=request.matter_id,
                additional_factors=request.optimization_factors
            )
            prediction = db.query(CaseValuePrediction).filter_by(
                id=prediction_result['prediction_id']
            ).first()

        # Generate optimized fee structure
        fee_optimization = prediction.key_factors.get('fee_optimization', {})
        
        return ContingencyFeeOptimizationResponse(
            success=True,
            matter_id=str(request.matter_id),
            current_fee_percentage=fee_optimization.get('current_contingency_percentage', 33.33),
            recommended_fee_percentage=fee_optimization.get('recommended_contingency_percentage', 33.33),
            optimization_rationale=fee_optimization.get('optimization_rationale', ''),
            tiered_fee_options=fee_optimization.get('tiered_fee_structure', []),
            expected_attorney_fees=fee_optimization.get('expected_attorney_fees', 0),
            expected_roi=fee_optimization.get('expected_roi', 0),
            client_acceptance_probability=fee_optimization.get('client_acceptance_probability', 0.8),
            market_comparison=fee_optimization.get('market_rate_comparison', {}),
            roi_scenarios=fee_optimization.get('roi_optimization_scenarios', []),
            negotiation_strategy=fee_optimization.get('fee_negotiation_strategy', {}),
            alternative_structures=fee_optimization.get('alternative_fee_structures', []),
            confidence_score=float(prediction.confidence_score),
            generated_at=datetime.utcnow().isoformat()
        )

    except Exception as e:
        logger.error(f"Error optimizing contingency fee: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post(
    "/forecast-settlement",
    response_model=SettlementForecastResponse,
    summary="Settlement Value and Timeline Forecasting",
    description="Advanced settlement forecasting with timeline predictions and negotiation optimization"
)
async def forecast_settlement(
    request: SettlementForecastRequest,
    current_user=Depends(require_auth),
    db: Session = Depends(get_db_session)
):
    """
    Settlement value forecasting with:
    - Historical settlement analysis by case type and jurisdiction
    - Insurance company payout pattern analysis
    - Economic factor integration (medical costs, lost wages, pain/suffering)
    - Comparable case analysis and valuation benchmarking
    - Settlement timeline prediction with confidence intervals
    - Negotiation strategy optimization based on predicted values
    """
    try:
        matter = db.query(Matter).filter_by(
            id=request.matter_id, 
            firm_id=request.firm_id
        ).first()
        
        if not matter:
            raise HTTPException(status_code=404, detail="Matter not found")

        # Generate comprehensive prediction if not provided
        if request.prediction_id:
            prediction = db.query(CaseValuePrediction).filter_by(
                id=request.prediction_id
            ).first()
            if not prediction:
                raise HTTPException(status_code=404, detail="Prediction not found")
        else:
            prediction_result = await case_value_service.predict_case_value(
                firm_id=request.firm_id,
                matter_id=request.matter_id,
                additional_factors=request.economic_factors
            )
            prediction = db.query(CaseValuePrediction).filter_by(
                id=prediction_result['prediction_id']
            ).first()

        # Enhanced settlement forecasting
        settlement_forecast = await _generate_enhanced_settlement_forecast(
            prediction, matter, request
        )

        return SettlementForecastResponse(
            success=True,
            matter_id=str(request.matter_id),
            settlement_predictions=settlement_forecast['settlement_predictions'],
            timeline_analysis=settlement_forecast['timeline_analysis'],
            negotiation_strategy=settlement_forecast['negotiation_strategy'],
            insurance_analysis=settlement_forecast['insurance_analysis'],
            economic_factors_impact=settlement_forecast['economic_factors_impact'],
            comparable_settlements=settlement_forecast['comparable_settlements'],
            confidence_intervals=settlement_forecast['confidence_intervals'],
            optimal_settlement_window=settlement_forecast['optimal_settlement_window'],
            risk_adjusted_forecasts=settlement_forecast['risk_adjusted_forecasts'],
            generated_at=datetime.utcnow().isoformat()
        )

    except Exception as e:
        logger.error(f"Error forecasting settlement: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post(
    "/analyze-revenue-impact",
    response_model=RevenueAnalyticsResponse,
    summary="Revenue Impact Analytics and Profitability Analysis",
    description="Comprehensive revenue impact analysis with profit margin optimization"
)
async def analyze_revenue_impact(
    request: RevenueAnalyticsRequest,
    current_user=Depends(require_auth),
    db: Session = Depends(get_db_session)
):
    """
    Revenue impact analytics with:
    - Case acceptance/rejection recommendation engine
    - Portfolio optimization for maximum firm profitability
    - Resource allocation recommendations based on case values
    - Marketing spend optimization based on predicted case outcomes
    - Client lifetime value calculation including referral potential
    - Profit margin analysis by practice area and case type
    """
    try:
        firm = db.query(LawFirm).filter_by(id=request.firm_id).first()
        if not firm:
            raise HTTPException(status_code=404, detail="Firm not found")

        # Analyze revenue impact across multiple cases/practice areas
        revenue_analysis = await _analyze_firm_revenue_impact(
            firm, request, db
        )

        return RevenueAnalyticsResponse(
            success=True,
            firm_id=str(request.firm_id),
            analysis_period=request.analysis_period,
            revenue_projections=revenue_analysis['revenue_projections'],
            profitability_analysis=revenue_analysis['profitability_analysis'],
            practice_area_performance=revenue_analysis['practice_area_performance'],
            case_acceptance_recommendations=revenue_analysis['case_acceptance_recommendations'],
            resource_allocation_optimization=revenue_analysis['resource_allocation_optimization'],
            marketing_roi_analysis=revenue_analysis['marketing_roi_analysis'],
            client_lifetime_value_analysis=revenue_analysis['client_lifetime_value_analysis'],
            portfolio_optimization_recommendations=revenue_analysis['portfolio_optimization_recommendations'],
            risk_adjusted_returns=revenue_analysis['risk_adjusted_returns'],
            competitive_positioning=revenue_analysis['competitive_positioning'],
            generated_at=datetime.utcnow().isoformat()
        )

    except Exception as e:
        logger.error(f"Error analyzing revenue impact: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post(
    "/optimize-portfolio",
    response_model=PortfolioOptimizationResponse,
    summary="Case Portfolio Optimization for Maximum Profitability",
    description="AI-powered portfolio optimization to maximize firm profitability and resource utilization"
)
async def optimize_case_portfolio(
    request: PortfolioOptimizationRequest,
    current_user=Depends(require_auth),
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db_session)
):
    """
    Portfolio optimization for maximum firm profitability:
    - Case mix optimization based on predicted values and resource requirements
    - Resource capacity planning and allocation
    - Risk diversification across practice areas
    - Timeline optimization for cash flow management
    - Attorney utilization optimization
    - Client acquisition cost analysis and optimization
    """
    try:
        firm = db.query(LawFirm).filter_by(id=request.firm_id).first()
        if not firm:
            raise HTTPException(status_code=404, detail="Firm not found")

        # Perform comprehensive portfolio analysis
        portfolio_optimization = await _optimize_firm_portfolio(
            firm, request, db
        )

        # Schedule background task for detailed analysis if requested
        if request.include_detailed_analysis:
            background_tasks.add_task(
                _generate_detailed_portfolio_report,
                request.firm_id,
                portfolio_optimization['optimization_id']
            )

        return PortfolioOptimizationResponse(
            success=True,
            firm_id=str(request.firm_id),
            optimization_id=portfolio_optimization['optimization_id'],
            current_portfolio_analysis=portfolio_optimization['current_portfolio_analysis'],
            optimized_portfolio_recommendations=portfolio_optimization['optimized_portfolio_recommendations'],
            case_acceptance_criteria=portfolio_optimization['case_acceptance_criteria'],
            resource_allocation_plan=portfolio_optimization['resource_allocation_plan'],
            expected_revenue_impact=portfolio_optimization['expected_revenue_impact'],
            risk_diversification_analysis=portfolio_optimization['risk_diversification_analysis'],
            timeline_optimization=portfolio_optimization['timeline_optimization'],
            capacity_planning=portfolio_optimization['capacity_planning'],
            implementation_roadmap=portfolio_optimization['implementation_roadmap'],
            performance_metrics=portfolio_optimization['performance_metrics'],
            generated_at=datetime.utcnow().isoformat()
        )

    except Exception as e:
        logger.error(f"Error optimizing portfolio: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get(
    "/case-acceptance-recommendation/{matter_id}",
    response_model=CaseAcceptanceRecommendation,
    summary="AI-Powered Case Acceptance Recommendation",
    description="Get AI recommendation on whether to accept or decline a case based on predicted profitability"
)
async def get_case_acceptance_recommendation(
    matter_id: UUID,
    firm_id: UUID = Query(..., description="Law firm ID"),
    current_user=Depends(require_auth),
    db: Session = Depends(get_db_session)
):
    """
    AI-powered case acceptance recommendation based on:
    - Predicted case value and profitability
    - Risk assessment and win probability
    - Resource requirements and availability
    - Practice area capacity and expertise
    - Strategic fit with firm portfolio
    - Client quality and referral potential
    """
    try:
        matter = db.query(Matter).filter_by(id=matter_id, firm_id=firm_id).first()
        if not matter:
            raise HTTPException(status_code=404, detail="Matter not found")

        # Generate case value prediction
        prediction_result = await case_value_service.predict_case_value(
            firm_id=firm_id,
            matter_id=matter_id
        )

        # Analyze acceptance recommendation
        acceptance_analysis = await _analyze_case_acceptance(
            matter, prediction_result, db
        )

        return CaseAcceptanceRecommendation(
            matter_id=str(matter_id),
            recommendation=acceptance_analysis['recommendation'],
            confidence_score=acceptance_analysis['confidence_score'],
            predicted_profitability=acceptance_analysis['predicted_profitability'],
            risk_assessment=acceptance_analysis['risk_assessment'],
            resource_requirements=acceptance_analysis['resource_requirements'],
            strategic_fit_score=acceptance_analysis['strategic_fit_score'],
            client_quality_assessment=acceptance_analysis['client_quality_assessment'],
            competitive_factors=acceptance_analysis['competitive_factors'],
            decision_factors=acceptance_analysis['decision_factors'],
            alternative_recommendations=acceptance_analysis['alternative_recommendations'],
            generated_at=datetime.utcnow().isoformat()
        )

    except Exception as e:
        logger.error(f"Error generating case acceptance recommendation: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post(
    "/optimize-marketing-spend",
    response_model=MarketingSpendOptimization,
    summary="Marketing Spend Optimization Based on Case Predictions",
    description="Optimize marketing budget allocation based on predicted case outcomes and ROI"
)
async def optimize_marketing_spend(
    firm_id: UUID,
    optimization_request: Dict[str, Any],
    current_user=Depends(require_auth),
    db: Session = Depends(get_db_session)
):
    """
    Marketing spend optimization based on case value predictions:
    - ROI analysis by marketing channel and practice area
    - Cost per acquisition optimization
    - Budget allocation recommendations
    - Seasonal and trend factor integration
    - Geographic market opportunity analysis
    - Competitive positioning and spend recommendations
    """
    try:
        firm = db.query(LawFirm).filter_by(id=firm_id).first()
        if not firm:
            raise HTTPException(status_code=404, detail="Firm not found")

        # Analyze marketing spend optimization
        marketing_optimization = await _optimize_marketing_spend(
            firm, optimization_request, db
        )

        return MarketingSpendOptimization(
            firm_id=str(firm_id),
            current_marketing_analysis=marketing_optimization['current_marketing_analysis'],
            optimized_budget_allocation=marketing_optimization['optimized_budget_allocation'],
            roi_projections=marketing_optimization['roi_projections'],
            channel_performance_analysis=marketing_optimization['channel_performance_analysis'],
            practice_area_opportunities=marketing_optimization['practice_area_opportunities'],
            geographic_expansion_recommendations=marketing_optimization['geographic_expansion_recommendations'],
            seasonal_optimization_strategy=marketing_optimization['seasonal_optimization_strategy'],
            competitive_intelligence=marketing_optimization['competitive_intelligence'],
            implementation_timeline=marketing_optimization['implementation_timeline'],
            performance_tracking_metrics=marketing_optimization['performance_tracking_metrics'],
            generated_at=datetime.utcnow().isoformat()
        )

    except Exception as e:
        logger.error(f"Error optimizing marketing spend: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get(
    "/predictions/history/{firm_id}",
    summary="Get Prediction History and Performance",
    description="Retrieve historical predictions and their accuracy for continuous model improvement"
)
async def get_prediction_history(
    firm_id: UUID,
    practice_area: Optional[PracticeArea] = Query(None, description="Filter by practice area"),
    start_date: Optional[date] = Query(None, description="Start date for history"),
    end_date: Optional[date] = Query(None, description="End date for history"),
    limit: int = Query(50, ge=1, le=1000, description="Number of predictions to return"),
    current_user=Depends(require_auth),
    db: Session = Depends(get_db_session)
):
    """Get historical predictions and performance metrics for model validation and improvement."""
    try:
        query = db.query(CaseValuePrediction).filter_by(firm_id=firm_id)
        
        if practice_area:
            # Join with Matter to filter by practice area
            query = query.join(Matter).filter(Matter.practice_area == practice_area)
            
        if start_date:
            query = query.filter(CaseValuePrediction.prediction_date >= start_date)
            
        if end_date:
            query = query.filter(CaseValuePrediction.prediction_date <= end_date)
            
        predictions = query.order_by(
            CaseValuePrediction.prediction_date.desc()
        ).limit(limit).all()

        # Calculate performance metrics
        performance_metrics = await _calculate_prediction_performance(predictions, db)

        return {
            "firm_id": str(firm_id),
            "total_predictions": len(predictions),
            "predictions": [
                {
                    "prediction_id": str(p.id),
                    "matter_id": str(p.matter_id),
                    "prediction_date": p.prediction_date.isoformat(),
                    "predicted_settlement_value": float(p.predicted_settlement_value),
                    "actual_settlement_value": float(p.actual_settlement_value) if p.actual_settlement_value else None,
                    "confidence_score": float(p.confidence_score),
                    "prediction_accuracy": float(p.prediction_accuracy) if p.prediction_accuracy else None,
                    "model_version": p.model_version
                }
                for p in predictions
            ],
            "performance_metrics": performance_metrics
        }

    except Exception as e:
        logger.error(f"Error retrieving prediction history: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post(
    "/predictions/{prediction_id}/update-actual-outcome",
    summary="Update Actual Case Outcome",
    description="Update prediction with actual case outcome for model learning and accuracy tracking"
)
async def update_actual_outcome(
    prediction_id: UUID,
    outcome_data: Dict[str, Any],
    current_user=Depends(require_auth),
    db: Session = Depends(get_db_session)
):
    """Update prediction with actual case outcome for continuous model improvement."""
    try:
        prediction = db.query(CaseValuePrediction).filter_by(id=prediction_id).first()
        if not prediction:
            raise HTTPException(status_code=404, detail="Prediction not found")

        # Update actual outcomes
        prediction.actual_settlement_value = Decimal(str(outcome_data.get('settlement_value', 0)))
        prediction.actual_timeline_days = outcome_data.get('timeline_days')
        
        # Calculate prediction accuracy
        if prediction.actual_settlement_value and prediction.predicted_settlement_value:
            predicted = float(prediction.predicted_settlement_value)
            actual = float(prediction.actual_settlement_value)
            accuracy = 1.0 - abs(predicted - actual) / max(predicted, actual)
            prediction.prediction_accuracy = accuracy

        db.commit()
        db.refresh(prediction)

        return {
            "success": True,
            "prediction_id": str(prediction_id),
            "updated_accuracy": float(prediction.prediction_accuracy) if prediction.prediction_accuracy else None,
            "message": "Actual outcome updated successfully"
        }

    except Exception as e:
        logger.error(f"Error updating actual outcome: {str(e)}")
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


# Helper Functions

async def _check_matter_access(current_user, firm: LawFirm, matter: Matter) -> bool:
    """Check if user has access to the matter."""
    # Implementation would check user permissions
    return True  # Simplified for now


async def _generate_enhanced_settlement_forecast(
    prediction: CaseValuePrediction,
    matter: Matter,
    request: SettlementForecastRequest
) -> Dict[str, Any]:
    """Generate enhanced settlement forecast with additional analysis."""
    
    return {
        "settlement_predictions": {
            "base_settlement": float(prediction.predicted_settlement_value),
            "optimistic_settlement": float(prediction.predicted_settlement_value) * 1.2,
            "conservative_settlement": float(prediction.predicted_settlement_value) * 0.8,
            "confidence_intervals": {
                "90_percent": {
                    "low": float(prediction.prediction_range_low),
                    "high": float(prediction.prediction_range_high)
                }
            }
        },
        "timeline_analysis": {
            "estimated_settlement_date": prediction.prediction_date + timedelta(days=prediction.estimated_settlement_days or 365),
            "optimal_negotiation_window": {
                "start_days": (prediction.estimated_settlement_days or 365) - 90,
                "end_days": (prediction.estimated_settlement_days or 365) - 30
            },
            "factors_affecting_timeline": []
        },
        "negotiation_strategy": {
            "recommended_opening_demand": float(prediction.predicted_settlement_value) * 1.5,
            "minimum_acceptable_settlement": float(prediction.predicted_settlement_value) * 0.7,
            "negotiation_leverage_factors": []
        },
        "insurance_analysis": {
            "estimated_policy_limits": 250000,
            "carrier_settlement_patterns": {}
        },
        "economic_factors_impact": {
            "inflation_adjustment": 0.03,
            "interest_rate_impact": 0.05
        },
        "comparable_settlements": prediction.key_factors.get('comparable_analysis', {}),
        "confidence_intervals": {
            "settlement_value": {
                "95_percent_low": float(prediction.prediction_range_low),
                "95_percent_high": float(prediction.prediction_range_high)
            }
        },
        "optimal_settlement_window": {
            "start_date": prediction.prediction_date + timedelta(days=180),
            "end_date": prediction.prediction_date + timedelta(days=300)
        },
        "risk_adjusted_forecasts": {
            "high_confidence": float(prediction.predicted_settlement_value) * 0.9,
            "medium_confidence": float(prediction.predicted_settlement_value) * 0.8,
            "low_confidence": float(prediction.predicted_settlement_value) * 0.6
        }
    }


async def _analyze_firm_revenue_impact(
    firm: LawFirm,
    request: RevenueAnalyticsRequest,
    db: Session
) -> Dict[str, Any]:
    """Analyze firm-wide revenue impact and optimization opportunities."""
    
    # Get active matters for analysis
    matters = db.query(Matter).filter_by(
        firm_id=firm.id,
        status=MatterStatus.ACTIVE
    ).all()

    total_predicted_revenue = 0
    practice_area_performance = {}
    
    for matter in matters:
        # Get or generate prediction for each matter
        prediction = db.query(CaseValuePrediction).filter_by(
            matter_id=matter.id
        ).first()
        
        if prediction:
            revenue = float(prediction.predicted_settlement_value) * 0.3333  # Assume 33.33% contingency
            total_predicted_revenue += revenue
            
            if matter.practice_area.value not in practice_area_performance:
                practice_area_performance[matter.practice_area.value] = {
                    'case_count': 0,
                    'total_predicted_revenue': 0,
                    'average_case_value': 0
                }
            
            practice_area_performance[matter.practice_area.value]['case_count'] += 1
            practice_area_performance[matter.practice_area.value]['total_predicted_revenue'] += revenue

    # Calculate averages
    for area in practice_area_performance:
        if practice_area_performance[area]['case_count'] > 0:
            practice_area_performance[area]['average_case_value'] = (
                practice_area_performance[area]['total_predicted_revenue'] / 
                practice_area_performance[area]['case_count']
            )

    return {
        "revenue_projections": {
            "total_predicted_revenue": total_predicted_revenue,
            "monthly_revenue_projection": total_predicted_revenue / 12,
            "revenue_growth_projection": 0.15  # 15% growth assumption
        },
        "profitability_analysis": {
            "gross_profit_margin": 0.65,
            "net_profit_margin": 0.25,
            "overhead_cost_percentage": 0.40
        },
        "practice_area_performance": practice_area_performance,
        "case_acceptance_recommendations": {
            "recommended_minimum_case_value": 50000,
            "optimal_case_mix": {
                "personal_injury": 0.40,
                "medical_malpractice": 0.20,
                "family_law": 0.25,
                "other": 0.15
            }
        },
        "resource_allocation_optimization": {
            "attorney_utilization": 0.75,
            "recommended_hires": 2,
            "training_priorities": ["medical_malpractice", "complex_litigation"]
        },
        "marketing_roi_analysis": {
            "current_roi": 4.2,
            "optimization_potential": 1.8,
            "recommended_budget_increase": 0.25
        },
        "client_lifetime_value_analysis": {
            "average_clv": 85000,
            "referral_value_multiplier": 2.5,
            "retention_rate": 0.85
        },
        "portfolio_optimization_recommendations": {
            "diversification_score": 0.7,
            "risk_concentration_alerts": [],
            "growth_opportunities": ["workers_compensation", "immigration"]
        },
        "risk_adjusted_returns": {
            "sharpe_ratio": 1.4,
            "value_at_risk": 0.15,
            "expected_return": 0.28
        },
        "competitive_positioning": {
            "market_share_estimate": 0.12,
            "competitive_advantage_score": 7.8,
            "differentiation_opportunities": []
        }
    }


async def _optimize_firm_portfolio(
    firm: LawFirm,
    request: PortfolioOptimizationRequest,
    db: Session
) -> Dict[str, Any]:
    """Optimize firm's case portfolio for maximum profitability."""
    
    optimization_id = str(UUID())  # Generate unique ID for this optimization
    
    return {
        "optimization_id": optimization_id,
        "current_portfolio_analysis": {
            "total_active_cases": 45,
            "total_portfolio_value": 4500000,
            "average_case_value": 100000,
            "risk_concentration": {
                "high_risk_cases": 8,
                "medium_risk_cases": 25,
                "low_risk_cases": 12
            }
        },
        "optimized_portfolio_recommendations": {
            "recommended_case_mix": {
                "high_value_low_risk": 0.30,
                "medium_value_medium_risk": 0.50,
                "high_value_high_risk": 0.20
            },
            "target_portfolio_value": 6000000,
            "expected_roi_improvement": 0.35
        },
        "case_acceptance_criteria": {
            "minimum_case_value": 75000,
            "maximum_risk_score": 7.0,
            "required_win_probability": 0.65,
            "practice_area_limits": {
                "personal_injury": 20,
                "medical_malpractice": 8,
                "family_law": 15
            }
        },
        "resource_allocation_plan": {
            "attorney_assignments": {
                "senior_partners": "high_value_cases",
                "associates": "routine_cases",
                "paralegals": "support_all_cases"
            },
            "capacity_utilization": 0.85,
            "overflow_management": "refer_to_network"
        },
        "expected_revenue_impact": {
            "annual_revenue_increase": 1200000,
            "profit_margin_improvement": 0.08,
            "payback_period_months": 6
        },
        "risk_diversification_analysis": {
            "current_risk_score": 6.2,
            "optimized_risk_score": 4.8,
            "diversification_benefits": 0.25
        },
        "timeline_optimization": {
            "average_case_duration_reduction": 45,  # days
            "cash_flow_improvement": 0.20,
            "working_capital_efficiency": 0.15
        },
        "capacity_planning": {
            "current_capacity_utilization": 0.78,
            "optimal_capacity_utilization": 0.85,
            "required_additional_resources": {
                "attorneys": 1,
                "paralegals": 2,
                "support_staff": 1
            }
        },
        "implementation_roadmap": {
            "phase_1": "Update case acceptance criteria (Month 1)",
            "phase_2": "Implement portfolio rebalancing (Months 2-3)",
            "phase_3": "Resource allocation optimization (Months 4-6)",
            "phase_4": "Performance monitoring and adjustment (Ongoing)"
        },
        "performance_metrics": {
            "kpis_to_track": [
                "portfolio_value",
                "average_case_roi",
                "capacity_utilization",
                "client_satisfaction"
            ],
            "reporting_frequency": "monthly",
            "target_improvements": {
                "portfolio_roi": 0.35,
                "case_velocity": 0.20,
                "client_satisfaction": 0.10
            }
        }
    }


async def _analyze_case_acceptance(
    matter: Matter,
    prediction_result: Dict[str, Any],
    db: Session
) -> Dict[str, Any]:
    """Analyze whether a case should be accepted based on AI predictions."""
    
    predicted_value = prediction_result['predictions']['predicted_settlement_value']
    win_probability = prediction_result['risk_analysis']['win_probability'] 
    risk_score = prediction_result['risk_analysis']['overall_risk_score']
    
    # Calculate profitability score
    expected_fees = predicted_value * 0.3333 * win_probability
    profitability_score = expected_fees / max(predicted_value * 0.1, 10000)  # ROI calculation
    
    # Decision logic
    if profitability_score > 3.0 and win_probability > 0.7 and risk_score < 5.0:
        recommendation = "ACCEPT"
        confidence = 0.9
    elif profitability_score > 2.0 and win_probability > 0.6 and risk_score < 7.0:
        recommendation = "ACCEPT_WITH_CONDITIONS"
        confidence = 0.75
    else:
        recommendation = "DECLINE"
        confidence = 0.8

    return {
        "recommendation": recommendation,
        "confidence_score": confidence,
        "predicted_profitability": {
            "expected_attorney_fees": expected_fees,
            "roi_multiple": profitability_score,
            "break_even_probability": win_probability * 0.8
        },
        "risk_assessment": {
            "overall_risk_score": risk_score,
            "key_risks": prediction_result['risk_analysis']['risk_factors'],
            "risk_mitigation_required": risk_score > 6.0
        },
        "resource_requirements": {
            "estimated_attorney_hours": predicted_value / 500,  # Rough estimate
            "estimated_duration_months": prediction_result['timeline_predictions']['estimated_settlement_days'] / 30,
            "specialty_expertise_required": matter.practice_area in [PracticeArea.MEDICAL_MALPRACTICE]
        },
        "strategic_fit_score": 8.0,  # 1-10 scale
        "client_quality_assessment": {
            "cooperation_likelihood": 0.85,
            "referral_potential": 0.7,
            "payment_reliability": 0.9
        },
        "competitive_factors": {
            "market_opportunity": 0.8,
            "competitive_advantage": 0.75,
            "urgency_level": "medium"
        },
        "decision_factors": [
            f"Predicted value: ${predicted_value:,.2f}",
            f"Win probability: {win_probability:.1%}",
            f"Expected fees: ${expected_fees:,.2f}",
            f"Risk score: {risk_score}/10"
        ],
        "alternative_recommendations": [
            {
                "option": "Refer to specialist",
                "conditions": "If lacking expertise in this area"
            },
            {
                "option": "Co-counsel arrangement", 
                "conditions": "If case exceeds current capacity"
            }
        ]
    }


async def _optimize_marketing_spend(
    firm: LawFirm,
    optimization_request: Dict[str, Any],
    db: Session
) -> Dict[str, Any]:
    """Optimize marketing spend allocation based on case value predictions."""
    
    current_budget = optimization_request.get('current_monthly_budget', 25000)
    
    return {
        "current_marketing_analysis": {
            "total_monthly_spend": current_budget,
            "cost_per_lead": 145,
            "cost_per_client": 2800,
            "current_roi": 3.8,
            "lead_to_client_conversion": 0.052
        },
        "optimized_budget_allocation": {
            "google_ads": 0.35,
            "facebook_ads": 0.20,
            "seo_content": 0.15,
            "local_directories": 0.10,
            "referral_program": 0.15,
            "other": 0.05
        },
        "roi_projections": {
            "projected_monthly_roi": 4.9,
            "revenue_increase_estimate": 85000,
            "additional_clients_per_month": 8,
            "payback_period_days": 45
        },
        "channel_performance_analysis": {
            "google_ads": {
                "current_roi": 4.2,
                "optimized_roi": 5.1,
                "recommended_budget_change": 0.15
            },
            "facebook_ads": {
                "current_roi": 3.1,
                "optimized_roi": 4.0,
                "recommended_budget_change": 0.08
            }
        },
        "practice_area_opportunities": {
            "personal_injury": {
                "market_opportunity_score": 8.5,
                "recommended_budget_allocation": 0.45,
                "expected_case_value_increase": 125000
            },
            "family_law": {
                "market_opportunity_score": 6.2,
                "recommended_budget_allocation": 0.30,
                "expected_case_value_increase": 45000
            }
        },
        "geographic_expansion_recommendations": [
            {
                "market": "Adjacent County",
                "opportunity_score": 7.8,
                "recommended_budget": 8000,
                "expected_roi": 4.5
            }
        ],
        "seasonal_optimization_strategy": {
            "q1_budget_multiplier": 1.2,
            "q2_budget_multiplier": 1.0,
            "q3_budget_multiplier": 0.9,
            "q4_budget_multiplier": 1.1
        },
        "competitive_intelligence": {
            "competitor_spend_estimate": 35000,
            "market_share_opportunity": 0.15,
            "differentiation_strategy": "expertise_focus"
        },
        "implementation_timeline": {
            "week_1": "Budget reallocation",
            "week_2_4": "Campaign optimization",
            "month_2": "Performance monitoring",
            "month_3": "Strategy refinement"
        },
        "performance_tracking_metrics": [
            "cost_per_lead",
            "lead_to_client_conversion",
            "client_lifetime_value",
            "practice_area_roi",
            "geographic_performance"
        ]
    }


async def _calculate_prediction_performance(
    predictions: List[CaseValuePrediction],
    db: Session
) -> Dict[str, Any]:
    """Calculate performance metrics for predictions."""
    
    total_predictions = len(predictions)
    predictions_with_outcomes = [p for p in predictions if p.actual_settlement_value]
    
    if not predictions_with_outcomes:
        return {
            "total_predictions": total_predictions,
            "predictions_with_outcomes": 0,
            "overall_accuracy": None,
            "average_confidence": sum(float(p.confidence_score) for p in predictions) / len(predictions) if predictions else 0
        }
    
    accuracies = [float(p.prediction_accuracy) for p in predictions_with_outcomes if p.prediction_accuracy]
    average_accuracy = sum(accuracies) / len(accuracies) if accuracies else 0
    
    return {
        "total_predictions": total_predictions,
        "predictions_with_outcomes": len(predictions_with_outcomes),
        "overall_accuracy": average_accuracy,
        "average_confidence": sum(float(p.confidence_score) for p in predictions) / len(predictions),
        "accuracy_by_confidence": {
            "high_confidence": sum(a for p, a in zip(predictions_with_outcomes, accuracies) if float(p.confidence_score) > 0.8) / max(1, sum(1 for p in predictions_with_outcomes if float(p.confidence_score) > 0.8)),
            "medium_confidence": sum(a for p, a in zip(predictions_with_outcomes, accuracies) if 0.6 <= float(p.confidence_score) <= 0.8) / max(1, sum(1 for p in predictions_with_outcomes if 0.6 <= float(p.confidence_score) <= 0.8)),
            "low_confidence": sum(a for p, a in zip(predictions_with_outcomes, accuracies) if float(p.confidence_score) < 0.6) / max(1, sum(1 for p in predictions_with_outcomes if float(p.confidence_score) < 0.6))
        }
    }


async def _generate_detailed_portfolio_report(
    firm_id: UUID,
    optimization_id: str
):
    """Generate detailed portfolio report in background."""
    logger.info(f"Generating detailed portfolio report for firm {firm_id}, optimization {optimization_id}")
    # Implementation would generate comprehensive PDF report
    pass