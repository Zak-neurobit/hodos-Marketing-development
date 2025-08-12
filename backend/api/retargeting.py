"""
Advanced Retargeting API Endpoints
AI-powered retargeting campaign management
"""

from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, Query, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, Field

from core.database import get_db
from core.security import get_current_active_user
from models import User
from services.advanced_retargeting_service import AdvancedRetargetingService
from services.google_lsa_service import GoogleLSAService

router = APIRouter()


# Request/Response Models

class RetargetingCampaignRequest(BaseModel):
    """Request to create retargeting campaign"""
    name: str
    strategy: str = Field(
        default="dynamic_creative",
        regex="^(cart_abandonment|browse_abandonment|post_purchase|win_back|cross_sell|upsell|loyalty|predictive_churn|lookalike|sequential|dynamic_creative|weather_based|location_based|behavioral_trigger|sentiment_based)$"
    )
    target_segments: Optional[List[str]] = None
    channels: List[str] = Field(default=["facebook", "google", "email"])
    total_budget: float = Field(10000.0, ge=100)
    goal: str = Field(default="conversion")
    weather_targeting: bool = False
    
class BehavioralAudienceRequest(BaseModel):
    """Request to create behavioral audience"""
    name: str
    lookback_days: int = Field(90, ge=1, le=365)
    min_page_views: int = Field(3, ge=1)
    min_time_on_site: int = Field(120, ge=0)  # seconds
    include_cart_abandoners: bool = True
    include_browsers: bool = True
    exclude_recent_purchasers: bool = True
    
class SequentialRetargetingRequest(BaseModel):
    """Request for sequential retargeting"""
    name: str
    stages: List[Dict[str, Any]] = Field(
        default=[
            {"name": "Awareness", "duration_days": 3},
            {"name": "Consideration", "duration_days": 5},
            {"name": "Decision", "duration_days": 7}
        ]
    )
    creative_theme: str = "product_journey"
    progression_triggers: Optional[Dict[str, Any]] = None
    
class PredictiveRetargetingRequest(BaseModel):
    """Request for predictive retargeting"""
    name: str
    prediction_types: List[str] = Field(
        default=["churn", "ltv", "next_purchase"],
        description="Types of predictions to use"
    )
    confidence_threshold: float = Field(0.7, ge=0.5, le=1.0)
    
class DCOCampaignRequest(BaseModel):
    """Dynamic Creative Optimization request"""
    name: str
    num_variants: int = Field(100, ge=10, le=1000)
    personalization_level: str = Field(
        default="high",
        regex="^(low|medium|high)$"
    )
    brand_guidelines: Optional[Dict[str, Any]] = None
    
class WeatherRetargetingRequest(BaseModel):
    """Weather-based retargeting request"""
    name: str
    triggers: Optional[List[Dict[str, Any]]] = None
    creative_themes: Optional[Dict[str, Any]] = None

class LSASetupRequest(BaseModel):
    """Google LSA setup request"""
    business_info: Dict[str, Any] = Field(
        ...,
        description="Business name, phone, address, license info"
    )
    practice_areas: List[str] = Field(
        ...,
        description="List of practice areas (personal_injury, criminal_defense, etc)"
    )
    service_areas: List[Dict[str, Any]] = Field(
        ...,
        description="Service area configuration"
    )
    monthly_budget: float = Field(..., ge=500)
    
class LSACallMonitoringRequest(BaseModel):
    """LSA call monitoring request"""
    lsa_account_id: str
    recording_url: str
    google_call_id: str
    caller_phone: Optional[str] = None
    duration: Optional[int] = None
    charged_amount: Optional[float] = None


# Retargeting Campaign Endpoints

@router.post("/campaigns/advanced")
async def create_advanced_campaign(
    workspace_id: str,
    request: RetargetingCampaignRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Create an advanced AI-powered retargeting campaign."""
    
    service = AdvancedRetargetingService(db)
    
    try:
        result = await service.create_advanced_retargeting_campaign(
            workspace_id=workspace_id,
            campaign_data=request.dict()
        )
        
        # Schedule background optimization
        background_tasks.add_task(
            service.optimize_retargeting_performance,
            result["campaign_id"]
        )
        
        return {
            "success": True,
            "campaign": result,
            "message": "Advanced retargeting campaign created successfully"
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to create campaign: {str(e)}"
        )


@router.post("/audiences/behavioral")
async def create_behavioral_audience(
    workspace_id: str,
    request: BehavioralAudienceRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Create a behavioral retargeting audience."""
    
    service = AdvancedRetargetingService(db)
    
    try:
        behavior_criteria = {
            "name": request.name,
            "lookback_days": request.lookback_days,
            "min_page_views": request.min_page_views,
            "min_time_on_site": request.min_time_on_site,
            "include_cart_abandoners": request.include_cart_abandoners,
            "include_browsers": request.include_browsers,
            "exclude_recent_purchasers": request.exclude_recent_purchasers
        }
        
        result = await service.build_behavioral_audience(
            workspace_id=workspace_id,
            behavior_criteria=behavior_criteria
        )
        
        return {
            "success": True,
            "audience": result,
            "insights": {
                "recommendation": "This audience shows high purchase intent based on behavioral patterns",
                "optimal_channels": ["facebook", "google_display", "email"]
            }
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to create audience: {str(e)}"
        )


@router.post("/campaigns/sequential")
async def create_sequential_campaign(
    workspace_id: str,
    request: SequentialRetargetingRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Create a sequential retargeting campaign."""
    
    service = AdvancedRetargetingService(db)
    
    try:
        result = await service.create_sequential_retargeting(
            workspace_id=workspace_id,
            sequence_config=request.dict()
        )
        
        return {
            "success": True,
            "campaign": result,
            "journey_visualization": f"/api/retargeting/journey/{result['campaign_id']}/visualize"
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to create sequential campaign: {str(e)}"
        )


@router.post("/campaigns/predictive")
async def create_predictive_campaign(
    workspace_id: str,
    request: PredictiveRetargetingRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Create a predictive retargeting campaign."""
    
    service = AdvancedRetargetingService(db)
    
    try:
        result = await service.create_predictive_retargeting(
            workspace_id=workspace_id,
            prediction_config=request.dict()
        )
        
        return {
            "success": True,
            "campaign": result,
            "predictions": result["predictions_generated"],
            "ai_recommendations": [
                {
                    "type": "high_value_at_risk",
                    "action": "Immediate engagement with personalized offers",
                    "urgency": "high"
                },
                {
                    "type": "purchase_ready",
                    "action": "Show product reminders with social proof",
                    "urgency": "medium"
                }
            ]
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to create predictive campaign: {str(e)}"
        )


@router.post("/campaigns/dco")
async def create_dco_campaign(
    workspace_id: str,
    request: DCOCampaignRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Create a Dynamic Creative Optimization campaign."""
    
    service = AdvancedRetargetingService(db)
    
    try:
        result = await service.create_dynamic_creative_optimization(
            workspace_id=workspace_id,
            dco_config=request.dict()
        )
        
        return {
            "success": True,
            "campaign": result,
            "creative_preview": f"/api/retargeting/creatives/{result['campaign_id']}/preview",
            "optimization_dashboard": f"/api/retargeting/dco/{result['campaign_id']}/dashboard"
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to create DCO campaign: {str(e)}"
        )


@router.post("/campaigns/weather-based")
async def create_weather_campaign(
    workspace_id: str,
    request: WeatherRetargetingRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Create a weather-triggered retargeting campaign."""
    
    service = AdvancedRetargetingService(db)
    
    try:
        result = await service.create_weather_based_retargeting(
            workspace_id=workspace_id,
            weather_config=request.dict()
        )
        
        return {
            "success": True,
            "campaign": result,
            "current_weather_targeting": {
                "active_triggers": 2,
                "targeted_locations": result["monitored_locations"],
                "next_update": datetime.utcnow() + timedelta(hours=1)
            }
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to create weather campaign: {str(e)}"
        )


# Campaign Optimization Endpoints

@router.post("/campaigns/{campaign_id}/optimize")
async def optimize_campaign(
    campaign_id: str,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Trigger ML optimization for a retargeting campaign."""
    
    service = AdvancedRetargetingService(db)
    
    # Run optimization in background
    background_tasks.add_task(
        service.optimize_retargeting_performance,
        campaign_id
    )
    
    return {
        "success": True,
        "message": "Optimization started",
        "status_url": f"/api/retargeting/campaigns/{campaign_id}/optimization-status"
    }


@router.get("/campaigns/{campaign_id}/performance")
async def get_campaign_performance(
    campaign_id: str,
    days: int = Query(7, ge=1, le=90),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get detailed performance metrics for a retargeting campaign."""
    
    # This would fetch real performance data
    # Returning mock data for demonstration
    
    return {
        "success": True,
        "campaign_id": campaign_id,
        "period": f"Last {days} days",
        "metrics": {
            "impressions": 125000,
            "clicks": 3750,
            "ctr": 3.0,
            "conversions": 187,
            "conversion_rate": 4.99,
            "spend": 4500.00,
            "roas": 8.5,
            "cpa": 24.06
        },
        "segment_performance": [
            {
                "segment": "High Intent Cart Abandoners",
                "conversions": 89,
                "roas": 12.3
            },
            {
                "segment": "Browse Abandoners",
                "conversions": 56,
                "roas": 6.7
            },
            {
                "segment": "Lookalike - High Value",
                "conversions": 42,
                "roas": 5.2
            }
        ],
        "ai_insights": [
            {
                "type": "opportunity",
                "insight": "Cart abandoners respond 3x better to urgency messaging",
                "recommendation": "Increase urgency in creative for this segment"
            },
            {
                "type": "optimization",
                "insight": "Performance peaks between 7-10 PM EST",
                "recommendation": "Shift 20% more budget to evening hours"
            }
        ]
    }


# Google LSA Endpoints

@router.post("/lsa/setup")
async def setup_lsa_account(
    workspace_id: str,
    request: LSASetupRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Set up Google Local Services Ads account."""
    
    lsa_service = GoogleLSAService(db)
    
    try:
        result = await lsa_service.setup_lsa_account(
            workspace_id=workspace_id,
            business_info=request.business_info,
            practice_areas=request.practice_areas,
            service_areas=request.service_areas,
            budget=request.monthly_budget
        )
        
        return {
            "success": True,
            "lsa_account": result,
            "next_steps": [
                "Complete Google verification process",
                "Enable call recording in LSA dashboard",
                "Review automated monitoring settings"
            ]
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to setup LSA account: {str(e)}"
        )


@router.post("/lsa/monitor-call")
async def monitor_lsa_call(
    request: LSACallMonitoringRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Monitor and analyze an LSA call recording."""
    
    lsa_service = GoogleLSAService(db)
    
    try:
        # Process call in background for faster response
        background_tasks.add_task(
            lsa_service.monitor_call_recording,
            request.lsa_account_id,
            {
                "recording_url": request.recording_url,
                "google_call_id": request.google_call_id,
                "caller_phone": request.caller_phone,
                "duration": request.duration,
                "charged_amount": request.charged_amount
            }
        )
        
        return {
            "success": True,
            "message": "Call recording queued for analysis",
            "status_url": f"/api/lsa/calls/{request.google_call_id}/status"
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to process call: {str(e)}"
        )


@router.post("/lsa/request-refund/{call_recording_id}")
async def request_lsa_refund(
    call_recording_id: str,
    manual_reason: Optional[str] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Request refund for an LSA call."""
    
    lsa_service = GoogleLSAService(db)
    
    try:
        result = await lsa_service.request_lsa_refund(
            call_recording_id=call_recording_id,
            manual_reason=manual_reason
        )
        
        return {
            "success": True,
            "refund": result,
            "tracking_url": f"/api/lsa/refunds/{result['refund_id']}/status"
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to request refund: {str(e)}"
        )


@router.post("/lsa/{workspace_id}/optimize")
async def optimize_lsa_campaigns(
    workspace_id: str,
    optimization_window_days: int = Query(30, ge=7, le=90),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Optimize LSA campaigns based on performance."""
    
    lsa_service = GoogleLSAService(db)
    
    try:
        result = await lsa_service.optimize_lsa_campaigns(
            workspace_id=workspace_id,
            optimization_window_days=optimization_window_days
        )
        
        return {
            "success": True,
            "optimizations": result,
            "summary": {
                "accounts_optimized": result["accounts_optimized"],
                "total_recommendations": result["total_recommendations"],
                "auto_applied": result["auto_applied"],
                "estimated_improvement": "15-25% reduction in cost per quality lead"
            }
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to optimize LSA campaigns: {str(e)}"
        )


# Analytics and Insights

@router.get("/insights/retargeting-opportunities")
async def get_retargeting_opportunities(
    workspace_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get AI-powered retargeting opportunities."""
    
    # This would analyze data and return opportunities
    # Returning mock data for demonstration
    
    return {
        "success": True,
        "opportunities": [
            {
                "type": "high_value_cart_abandoners",
                "potential_revenue": 45000,
                "audience_size": 1200,
                "confidence": 0.89,
                "recommendation": "Launch sequential campaign with urgency messaging"
            },
            {
                "type": "dormant_high_ltv_customers",
                "potential_revenue": 32000,
                "audience_size": 800,
                "confidence": 0.76,
                "recommendation": "Win-back campaign with exclusive offers"
            },
            {
                "type": "cross_sell_opportunity",
                "potential_revenue": 28000,
                "audience_size": 2500,
                "confidence": 0.82,
                "recommendation": "Product recommendation campaign based on purchase history"
            }
        ],
        "total_potential_revenue": 105000,
        "implementation_priority": [
            "high_value_cart_abandoners",
            "cross_sell_opportunity",
            "dormant_high_ltv_customers"
        ]
    }


@router.get("/dashboard")
async def get_retargeting_dashboard(
    workspace_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get comprehensive retargeting dashboard data."""
    
    # This would aggregate all retargeting data
    # Returning mock data for demonstration
    
    return {
        "success": True,
        "overview": {
            "active_campaigns": 12,
            "total_audience_size": 45000,
            "total_spend_mtd": 18500,
            "total_revenue_mtd": 156000,
            "overall_roas": 8.43
        },
        "campaign_performance": [
            {
                "name": "Dynamic Cart Recovery",
                "type": "cart_abandonment",
                "roas": 12.5,
                "status": "performing"
            },
            {
                "name": "Weather-Triggered Summer",
                "type": "weather_based",
                "roas": 6.8,
                "status": "optimizing"
            }
        ],
        "ai_recommendations": [
            {
                "priority": "high",
                "recommendation": "Increase budget for cart abandonment by 25%",
                "expected_impact": "+$12,000 revenue"
            },
            {
                "priority": "medium",
                "recommendation": "Test new creative variants for browse abandoners",
                "expected_impact": "+15% CTR"
            }
        ],
        "lsa_summary": {
            "total_calls": 245,
            "quality_calls": 189,
            "refunds_requested": 23,
            "refunds_approved": 19,
            "cost_savings": 2850
        }
    }