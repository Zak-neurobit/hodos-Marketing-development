"""
Attribution Modeling API Endpoints
Advanced multi-touch attribution with ML insights
"""

from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, Field

from core.database import get_db
from core.security import get_current_active_user
from models import User
from services.attribution_service import AttributionService

router = APIRouter()


# Request/Response Models

class AttributionAnalysisRequest(BaseModel):
    """Request for attribution analysis"""
    model_type: str = Field(
        default="data_driven",
        regex="^(last_click|first_click|linear|time_decay|position_based|data_driven|markov_chain|shapley_value)$"
    )
    start_date: datetime
    end_date: datetime
    channels: Optional[List[str]] = None
    
class CustomerJourneyRequest(BaseModel):
    """Request for customer journey analysis"""
    customer_id: Optional[str] = None
    include_predictions: bool = True
    
class IncrementalityRequest(BaseModel):
    """Request for incrementality testing"""
    channel: str
    start_date: datetime
    end_date: datetime
    control_percentage: float = Field(0.1, ge=0.05, le=0.5)
    
class BudgetImpactRequest(BaseModel):
    """Request for budget impact prediction"""
    budget_changes: Dict[str, float] = Field(
        ..., 
        description="Channel to budget change percentage mapping"
    )
    prediction_period_days: int = Field(30, ge=7, le=90)


# Attribution Analysis Endpoints

@router.post("/analyze")
async def analyze_attribution(
    workspace_id: str,
    request: AttributionAnalysisRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Analyze attribution using specified model."""
    
    attribution_service = AttributionService()
    
    try:
        results = await attribution_service.analyze_attribution(
            workspace_id=workspace_id,
            date_range={
                "start": request.start_date,
                "end": request.end_date
            },
            model_type=request.model_type,
            db=db
        )
        
        return {
            "success": True,
            "data": results,
            "metadata": {
                "model_type": request.model_type,
                "date_range": {
                    "start": request.start_date.isoformat(),
                    "end": request.end_date.isoformat()
                },
                "analyzed_at": datetime.now().isoformat()
            }
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Attribution analysis failed: {str(e)}"
        )


@router.get("/compare-models")
async def compare_attribution_models(
    workspace_id: str,
    start_date: datetime = Query(...),
    end_date: datetime = Query(...),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Compare results across different attribution models."""
    
    attribution_service = AttributionService()
    
    try:
        comparison = await attribution_service.compare_attribution_models(
            workspace_id=workspace_id,
            date_range={
                "start": start_date,
                "end": end_date
            },
            db=db
        )
        
        return {
            "success": True,
            "data": comparison,
            "insights": [
                {
                    "type": "recommendation",
                    "title": "Model Selection",
                    "description": f"Based on your data, we recommend using the "
                                  f"{comparison['recommendation']['recommended_model']} model",
                    "confidence": comparison['recommendation']['confidence']
                }
            ]
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Model comparison failed: {str(e)}"
        )


# Customer Journey Endpoints

@router.post("/customer-journey")
async def analyze_customer_journey(
    workspace_id: str,
    request: CustomerJourneyRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Analyze customer journey patterns and paths."""
    
    attribution_service = AttributionService()
    
    try:
        journey_analysis = await attribution_service.get_customer_journey_analysis(
            workspace_id=workspace_id,
            customer_id=request.customer_id,
            db=db
        )
        
        return {
            "success": True,
            "data": journey_analysis,
            "summary": {
                "avg_touchpoints": journey_analysis["journey_metrics"]["avg_journey_length"],
                "avg_days_to_conversion": journey_analysis["journey_metrics"]["avg_time_to_conversion"],
                "most_common_path": journey_analysis["patterns"]["common_paths"][0][0] if journey_analysis["patterns"]["common_paths"] else None
            }
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Journey analysis failed: {str(e)}"
        )


@router.get("/journey-insights")
async def get_journey_insights(
    workspace_id: str,
    limit: int = Query(10, ge=1, le=50),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get AI-powered insights about customer journeys."""
    
    attribution_service = AttributionService()
    
    try:
        journey_analysis = await attribution_service.get_customer_journey_analysis(
            workspace_id=workspace_id,
            db=db
        )
        
        # Extract key insights
        insights = []
        
        # Journey length insight
        avg_length = journey_analysis["journey_metrics"]["avg_journey_length"]
        insights.append({
            "type": "metric",
            "title": "Average Journey Length",
            "description": f"Customers interact with {avg_length:.1f} touchpoints on average before converting",
            "recommendation": "Optimize for this journey length in your campaigns"
        })
        
        # Optimal path insight
        if journey_analysis["optimal_paths"]:
            top_path = journey_analysis["optimal_paths"][0]
            insights.append({
                "type": "optimization",
                "title": "Most Successful Path",
                "description": f"The journey '{top_path['path']}' has the highest conversion rate",
                "recommendation": "Prioritize budget for these channel sequences"
            })
        
        # Conversion rate by length
        conv_by_length = journey_analysis["patterns"]["conversion_by_length"]
        if conv_by_length:
            best_length = max(conv_by_length.items(), key=lambda x: x[1])[0]
            insights.append({
                "type": "strategy",
                "title": "Optimal Touchpoint Count",
                "description": f"Journeys with {best_length} touchpoints convert best",
                "recommendation": f"Design campaigns to guide users through {best_length} interactions"
            })
        
        return {
            "success": True,
            "insights": insights[:limit],
            "journey_metrics": journey_analysis["journey_metrics"]
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate journey insights: {str(e)}"
        )


# Incrementality Testing

@router.post("/incrementality")
async def test_incrementality(
    workspace_id: str,
    request: IncrementalityRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Test incremental impact of a marketing channel."""
    
    attribution_service = AttributionService()
    
    try:
        incrementality = await attribution_service.calculate_incrementality(
            workspace_id=workspace_id,
            channel=request.channel,
            date_range={
                "start": request.start_date,
                "end": request.end_date
            },
            db=db
        )
        
        return {
            "success": True,
            "data": incrementality,
            "summary": {
                "channel": request.channel,
                "lift_percentage": f"{incrementality.get('lift_percentage', 0):.1f}%",
                "is_significant": incrementality.get('statistical_significance', {}).get('is_significant', False),
                "recommendation": incrementality.get('recommendation', '')
            }
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Incrementality test failed: {str(e)}"
        )


# Budget Impact Prediction

@router.post("/predict-impact")
async def predict_budget_impact(
    workspace_id: str,
    request: BudgetImpactRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Predict impact of budget changes on conversions."""
    
    attribution_service = AttributionService()
    
    try:
        predictions = await attribution_service.predict_channel_impact(
            workspace_id=workspace_id,
            budget_changes=request.budget_changes,
            db=db
        )
        
        return {
            "success": True,
            "data": predictions,
            "summary": {
                "total_impact": predictions["total_impact"],
                "best_opportunity": max(
                    predictions["predictions"].items(),
                    key=lambda x: x[1]["conversion_change"]
                )[0] if predictions["predictions"] else None
            }
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Impact prediction failed: {str(e)}"
        )


# Channel Performance

@router.get("/channel-performance")
async def get_channel_performance(
    workspace_id: str,
    start_date: datetime = Query(...),
    end_date: datetime = Query(...),
    model_type: str = Query("data_driven"),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get detailed channel performance with attribution."""
    
    attribution_service = AttributionService()
    
    try:
        attribution = await attribution_service.analyze_attribution(
            workspace_id=workspace_id,
            date_range={
                "start": start_date,
                "end": end_date
            },
            model_type=model_type,
            db=db
        )
        
        # Format channel performance data
        channel_data = []
        
        for channel, performance in attribution["channel_performance"].items():
            roi_metrics = attribution["roi_metrics"].get(channel, {})
            
            channel_data.append({
                "channel": channel,
                "attributed_conversions": performance["conversions"],
                "attributed_revenue": performance["revenue"],
                "cost": roi_metrics.get("cost", 0),
                "roi": roi_metrics.get("roi", 0),
                "roas": roi_metrics.get("roas", 0),
                "cpa": roi_metrics.get("cpa", 0),
                "efficiency_score": performance["revenue"] / roi_metrics.get("cost", 1) if roi_metrics.get("cost", 0) > 0 else 0
            })
        
        # Sort by attributed revenue
        channel_data.sort(key=lambda x: x["attributed_revenue"], reverse=True)
        
        return {
            "success": True,
            "channels": channel_data,
            "model_used": model_type,
            "date_range": {
                "start": start_date.isoformat(),
                "end": end_date.isoformat()
            }
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get channel performance: {str(e)}"
        )


# Path Analysis

@router.get("/conversion-paths")
async def get_conversion_paths(
    workspace_id: str,
    limit: int = Query(20, ge=1, le=100),
    min_conversions: int = Query(5, ge=1),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get most common conversion paths."""
    
    attribution_service = AttributionService()
    
    try:
        journey_analysis = await attribution_service.get_customer_journey_analysis(
            workspace_id=workspace_id,
            db=db
        )
        
        # Filter and format paths
        paths = []
        for path, count in journey_analysis["patterns"]["common_paths"][:limit]:
            if count >= min_conversions:
                paths.append({
                    "path": path,
                    "conversions": count,
                    "channels": path.split(" -> "),
                    "touchpoints": len(path.split(" -> "))
                })
        
        return {
            "success": True,
            "paths": paths,
            "total_paths_analyzed": len(journey_analysis["patterns"]["common_paths"]),
            "filters": {
                "min_conversions": min_conversions,
                "limit": limit
            }
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get conversion paths: {str(e)}"
        )


# Attribution Dashboard

@router.get("/dashboard")
async def get_attribution_dashboard(
    workspace_id: str,
    days: int = Query(30, ge=7, le=90),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get comprehensive attribution dashboard data."""
    
    attribution_service = AttributionService()
    
    # Calculate date range
    end_date = datetime.now()
    start_date = end_date - timedelta(days=days)
    date_range = {"start": start_date, "end": end_date}
    
    try:
        # Get attribution analysis
        attribution = await attribution_service.analyze_attribution(
            workspace_id=workspace_id,
            date_range=date_range,
            model_type="data_driven",
            db=db
        )
        
        # Get journey analysis
        journey = await attribution_service.get_customer_journey_analysis(
            workspace_id=workspace_id,
            db=db
        )
        
        # Get model comparison
        comparison = await attribution_service.compare_attribution_models(
            workspace_id=workspace_id,
            date_range=date_range,
            db=db
        )
        
        # Build dashboard data
        dashboard = {
            "overview": {
                "total_conversions": attribution["summary"]["total_conversions"],
                "total_revenue": attribution["summary"]["total_revenue"],
                "avg_touchpoints": attribution["summary"]["avg_touchpoints"],
                "top_channel": attribution["summary"]["top_converting_channel"]
            },
            "channel_performance": [
                {
                    "channel": channel,
                    "conversions": data["conversions"],
                    "revenue": data["revenue"],
                    "roi": attribution["roi_metrics"].get(channel, {}).get("roi", 0)
                }
                for channel, data in sorted(
                    attribution["channel_performance"].items(),
                    key=lambda x: x[1]["revenue"],
                    reverse=True
                )[:10]
            ],
            "journey_insights": {
                "avg_journey_length": journey["journey_metrics"]["avg_journey_length"],
                "avg_time_to_conversion": journey["journey_metrics"]["avg_time_to_conversion"],
                "top_paths": journey["optimal_paths"][:5]
            },
            "model_comparison": {
                "recommended": comparison["recommendation"]["recommended_model"],
                "variance": comparison["variance_analysis"]["overall"]["avg_cv"]
            },
            "insights": attribution["insights"][:5],
            "date_range": {
                "start": start_date.isoformat(),
                "end": end_date.isoformat(),
                "days": days
            }
        }
        
        return {
            "success": True,
            "dashboard": dashboard
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate dashboard: {str(e)}"
        )


# Export Attribution Data

@router.get("/export")
async def export_attribution_data(
    workspace_id: str,
    start_date: datetime = Query(...),
    end_date: datetime = Query(...),
    model_type: str = Query("data_driven"),
    format: str = Query("csv", regex="^(csv|json|excel)$"),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Export attribution data in various formats."""
    
    attribution_service = AttributionService()
    
    try:
        # Get attribution data
        attribution = await attribution_service.analyze_attribution(
            workspace_id=workspace_id,
            date_range={
                "start": start_date,
                "end": end_date
            },
            model_type=model_type,
            db=db
        )
        
        # Format data for export
        export_data = {
            "summary": attribution["summary"],
            "channel_performance": attribution["channel_performance"],
            "roi_metrics": attribution["roi_metrics"],
            "model_used": model_type,
            "date_range": {
                "start": start_date.isoformat(),
                "end": end_date.isoformat()
            },
            "exported_at": datetime.now().isoformat()
        }
        
        if format == "json":
            return export_data
        else:
            # In production, convert to CSV or Excel format
            return {
                "success": True,
                "message": f"Export to {format} format would be implemented here",
                "data": export_data
            }
            
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Export failed: {str(e)}"
        )