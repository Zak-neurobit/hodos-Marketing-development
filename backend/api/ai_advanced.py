"""
Advanced AI Features API
Predictive analytics and automated creative generation endpoints
"""

from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, status, Query, Body
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, Field
from loguru import logger

from core.database import get_db
from api.auth import get_current_user
from models import User, Campaign
from services.predictive_analytics import PredictiveAnalyticsService
from services.automated_creative import AutomatedCreativeService
from models.ai_analytics import PredictionType

router = APIRouter()
predictive_service = PredictiveAnalyticsService()
creative_service = AutomatedCreativeService()


# Request/Response Models

class PerformancePredictionRequest(BaseModel):
    """Request for performance prediction"""
    campaign_id: str
    days_ahead: int = Field(default=7, ge=1, le=90)
    metrics: List[str] = Field(default=["conversions", "spend", "ctr"])


class BudgetOptimizationRequest(BaseModel):
    """Request for budget optimization"""
    campaign_id: str
    target_roas: float = Field(gt=0)
    constraints: Optional[Dict[str, Any]] = None


class AnomalyDetectionRequest(BaseModel):
    """Request for anomaly detection"""
    campaign_id: str
    sensitivity: str = Field(default="medium", pattern="^(low|medium|high)$")


class CreativeBatchRequest(BaseModel):
    """Request for batch creative generation"""
    campaign_id: str
    num_variations: int = Field(default=5, ge=1, le=20)
    target_platforms: List[str]
    test_mode: bool = False


class CreativeOptimizationRequest(BaseModel):
    """Request for creative optimization"""
    creative_id: str
    optimization_goals: List[str] = Field(
        default=["engagement", "conversion"],
        description="Goals: engagement, conversion, brand_awareness, clicks"
    )


class DynamicTemplateRequest(BaseModel):
    """Request to create dynamic template"""
    name: str
    description: Optional[str] = None
    category: str  # social, display, video, email
    platform: str  # facebook, google, tiktok, etc
    structure: Dict[str, Any]
    variables: Dict[str, Any]
    constraints: Dict[str, Any]
    generation_rules: Optional[Dict[str, Any]] = None
    optimization_goals: Optional[List[str]] = None


class ABTestRequest(BaseModel):
    """Request for A/B test"""
    campaign_id: str
    test_duration_hours: int = Field(default=24, ge=1, le=168)
    success_metrics: List[str] = Field(default=["ctr", "conversion_rate"])


# Predictive Analytics Endpoints

@router.post("/predict/performance")
async def predict_campaign_performance(
    request: PerformancePredictionRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Predict future campaign performance using AI"""
    
    try:
        predictions = await predictive_service.predict_campaign_performance(
            campaign_id=request.campaign_id,
            days_ahead=request.days_ahead,
            db=db
        )
        
        return {
            "status": "success",
            "predictions": predictions,
            "generated_at": datetime.utcnow()
        }
    except Exception as e:
        logger.error(f"Performance prediction error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate predictions"
        )


@router.post("/optimize/budget")
async def optimize_campaign_budget(
    request: BudgetOptimizationRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get AI-powered budget optimization recommendations"""
    
    try:
        optimization = await predictive_service.predict_optimal_budget(
            campaign_id=request.campaign_id,
            target_roas=request.target_roas,
            db=db
        )
        
        return {
            "status": "success",
            "optimization": optimization,
            "apply_url": f"/api/v1/campaigns/{request.campaign_id}/apply-budget"
        }
    except Exception as e:
        logger.error(f"Budget optimization error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to optimize budget"
        )


@router.post("/detect/anomalies")
async def detect_performance_anomalies(
    request: AnomalyDetectionRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Detect anomalies in campaign performance"""
    
    try:
        anomalies = await predictive_service.detect_anomalies(
            campaign_id=request.campaign_id,
            db=db
        )
        
        # Filter by sensitivity
        if request.sensitivity == "low":
            anomalies = [a for a in anomalies if a['severity'] in ['high', 'critical']]
        elif request.sensitivity == "medium":
            anomalies = [a for a in anomalies if a['severity'] != 'low']
        
        return {
            "status": "success",
            "anomalies_detected": len(anomalies),
            "anomalies": anomalies,
            "scan_timestamp": datetime.utcnow()
        }
    except Exception as e:
        logger.error(f"Anomaly detection error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to detect anomalies"
        )


@router.get("/predict/audience-segments/{workspace_id}")
async def predict_audience_segments(
    workspace_id: str,
    campaign_objectives: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Predict high-value audience segments"""
    
    campaign_data = {
        "objectives": campaign_objectives.split(",") if campaign_objectives else []
    }
    
    try:
        segments = await predictive_service.predict_audience_segments(
            workspace_id=workspace_id,
            campaign_data=campaign_data,
            db=db
        )
        
        return {
            "status": "success",
            "segments": segments,
            "recommendation_count": len(segments.get("recommendations", []))
        }
    except Exception as e:
        logger.error(f"Audience prediction error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to predict audience segments"
        )


@router.get("/forecast/trends/{workspace_id}")
async def forecast_marketing_trends(
    workspace_id: str,
    metrics: str = Query("conversions,spend,ctr,roas"),
    horizon_days: int = Query(30, ge=7, le=90),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Forecast marketing trends using AI"""
    
    metrics_list = metrics.split(",")
    
    try:
        forecasts = await predictive_service.forecast_trends(
            workspace_id=workspace_id,
            metrics=metrics_list,
            horizon_days=horizon_days,
            db=db
        )
        
        return {
            "status": "success",
            "forecasts": forecasts,
            "horizon": f"{horizon_days} days",
            "generated_at": datetime.utcnow()
        }
    except Exception as e:
        logger.error(f"Trend forecasting error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to forecast trends"
        )


# Automated Creative Endpoints

@router.post("/creative/generate-batch")
async def generate_creative_batch(
    request: CreativeBatchRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Generate batch of AI-powered creative variations"""
    
    try:
        result = await creative_service.generate_creative_batch(
            campaign_id=request.campaign_id,
            num_variations=request.num_variations,
            target_platforms=request.target_platforms,
            db=db
        )
        
        return {
            "status": "success",
            "result": result,
            "test_mode": request.test_mode
        }
    except Exception as e:
        logger.error(f"Creative batch generation error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate creatives"
        )


@router.post("/creative/generate-realtime")
async def generate_realtime_creative(
    campaign_id: str = Body(...),
    context: Dict[str, Any] = Body(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Generate creative in real-time based on context"""
    
    try:
        creative = await creative_service.generate_real_time_creative(
            campaign_id=campaign_id,
            context=context,
            db=db
        )
        
        return {
            "status": "success",
            "creative": creative,
            "generated_at": datetime.utcnow()
        }
    except Exception as e:
        logger.error(f"Real-time creative generation error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate real-time creative"
        )


@router.post("/creative/optimize")
async def optimize_creative(
    request: CreativeOptimizationRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Optimize existing creative using AI"""
    
    try:
        optimization_result = await creative_service.optimize_existing_creative(
            creative_id=request.creative_id,
            optimization_goals=request.optimization_goals,
            db=db
        )
        
        return {
            "status": "success",
            "optimization": optimization_result
        }
    except Exception as e:
        logger.error(f"Creative optimization error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to optimize creative"
        )


@router.post("/creative/templates")
async def create_dynamic_template(
    workspace_id: str,
    request: DynamicTemplateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Create AI-powered dynamic template"""
    
    try:
        template = await creative_service.create_dynamic_template(
            workspace_id=workspace_id,
            template_data=request.dict(),
            db=db
        )
        
        return {
            "status": "success",
            "template": template
        }
    except Exception as e:
        logger.error(f"Template creation error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create template"
        )


@router.post("/creative/ab-test")
async def run_creative_ab_test(
    request: ABTestRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Run automated A/B test for creatives"""
    
    try:
        test_result = await creative_service.run_creative_ab_test(
            campaign_id=request.campaign_id,
            test_duration_hours=request.test_duration_hours,
            db=db
        )
        
        return {
            "status": "success",
            "test": test_result
        }
    except Exception as e:
        logger.error(f"A/B test setup error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to set up A/B test"
        )


@router.get("/creative/patterns/{workspace_id}")
async def analyze_creative_patterns(
    workspace_id: str,
    time_period_days: int = Query(30, ge=7, le=180),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Analyze patterns in successful creatives"""
    
    try:
        analysis = await creative_service.analyze_creative_patterns(
            workspace_id=workspace_id,
            time_period_days=time_period_days,
            db=db
        )
        
        return {
            "status": "success",
            "analysis": analysis
        }
    except Exception as e:
        logger.error(f"Pattern analysis error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to analyze patterns"
        )


# AI Insights Endpoints

@router.get("/insights/{workspace_id}")
async def get_ai_insights(
    workspace_id: str,
    campaign_id: Optional[str] = Query(None),
    insight_type: Optional[str] = Query(None),
    limit: int = Query(10, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get AI-generated insights and recommendations"""
    
    from sqlalchemy import select, and_
    from models.ai_analytics import AIInsight
    
    query = select(AIInsight).where(
        AIInsight.workspace_id == workspace_id
    )
    
    if campaign_id:
        query = query.where(AIInsight.campaign_id == campaign_id)
    
    if insight_type:
        query = query.where(AIInsight.insight_type == insight_type)
    
    query = query.order_by(AIInsight.priority_score.desc()).limit(limit)
    
    result = await db.execute(query)
    insights = result.scalars().all()
    
    return {
        "status": "success",
        "insights": [
            {
                "id": str(insight.id),
                "type": insight.insight_type,
                "category": insight.category,
                "severity": insight.severity,
                "title": insight.title,
                "description": insight.description,
                "recommendations": insight.recommendations,
                "confidence_score": insight.confidence_score,
                "created_at": insight.created_at
            }
            for insight in insights
        ],
        "total_count": len(insights)
    }


@router.post("/insights/{insight_id}/feedback")
async def provide_insight_feedback(
    insight_id: str,
    feedback: str = Body(..., pattern="^(helpful|not_helpful|neutral)$"),
    action_taken: Optional[str] = Body(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Provide feedback on AI insights"""
    
    from sqlalchemy import select
    from models.ai_analytics import AIInsight
    
    result = await db.execute(
        select(AIInsight).where(AIInsight.id == insight_id)
    )
    insight = result.scalar_one_or_none()
    
    if not insight:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Insight not found"
        )
    
    insight.feedback = feedback
    insight.is_read = True
    if action_taken:
        insight.action_taken = action_taken
    
    await db.commit()
    
    return {
        "status": "success",
        "message": "Feedback recorded"
    }


# Model Management Endpoints

@router.get("/models/{workspace_id}")
async def list_predictive_models(
    workspace_id: str,
    model_type: Optional[str] = Query(None),
    is_active: bool = Query(True),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """List available predictive models"""
    
    from sqlalchemy import select, and_
    from models.ai_analytics import PredictiveModel
    
    query = select(PredictiveModel).where(
        and_(
            PredictiveModel.workspace_id == workspace_id,
            PredictiveModel.is_active == is_active
        )
    )
    
    if model_type:
        query = query.where(PredictiveModel.model_type == model_type)
    
    result = await db.execute(query)
    models = result.scalars().all()
    
    return {
        "status": "success",
        "models": [
            {
                "id": str(model.id),
                "name": model.name,
                "type": model.model_type,
                "prediction_type": model.prediction_type,
                "accuracy": model.accuracy,
                "last_updated": model.last_updated,
                "is_deployed": model.is_deployed
            }
            for model in models
        ],
        "total_count": len(models)
    }