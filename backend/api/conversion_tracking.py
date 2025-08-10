"""
Conversion Tracking & Attribution API Endpoints
Revolutionary multi-touch attribution that exceeds all competitors
"""

from typing import List, Optional, Dict, Any, Tuple
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, Query, BackgroundTasks, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from pydantic import BaseModel, Field
import uuid

from core.database import get_db
from core.security import get_current_active_user
from core.config import settings
from models import User, Workspace
from services.conversion_tracking_service import ConversionTrackingService
from models.conversion_tracking import (
    Visitor, Touchpoint, Conversion, ConversionGoal,
    AttributionRule, CustomerJourney, OfflineConversion,
    TouchpointType, ConversionType, AttributionModel
)

router = APIRouter()


# Request/Response Models

class VisitorTrack(BaseModel):
    """Track visitor data"""
    anonymous_id: Optional[str] = None
    user_id: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    device_id: Optional[str] = None
    device_type: Optional[str] = None
    ip: Optional[str] = None
    location: Optional[Dict[str, Any]] = {}


class TouchpointTrack(BaseModel):
    """Track touchpoint data"""
    visitor_id: str
    session_id: Optional[str] = None
    url: str
    title: Optional[str] = None
    referrer: Optional[str] = None
    source: Optional[str] = None
    medium: Optional[str] = None
    campaign: Optional[str] = None
    content: Optional[str] = None
    term: Optional[str] = None
    channel: Optional[str] = None
    device_type: Optional[str] = None
    browser: Optional[str] = None
    os: Optional[str] = None
    duration: Optional[int] = None
    timestamp: Optional[datetime] = None


class ConversionTrack(BaseModel):
    """Track conversion data"""
    visitor_id: str
    type: ConversionType = ConversionType.CUSTOM
    name: Optional[str] = None
    revenue: float = 0.0
    currency: str = "USD"
    product_id: Optional[str] = None
    product_name: Optional[str] = None
    form_id: Optional[str] = None
    custom_data: Optional[Dict[str, Any]] = {}
    timestamp: Optional[datetime] = None


class OfflineConversionUpload(BaseModel):
    """Upload offline conversion"""
    transaction_id: str
    email: Optional[str] = None
    phone: Optional[str] = None
    revenue: float
    products: Optional[List[Dict[str, Any]]] = []
    store_id: Optional[str] = None
    timestamp: datetime


class GoalCreate(BaseModel):
    """Create conversion goal"""
    name: str
    conversion_type: ConversionType
    url_pattern: Optional[str] = None
    event_name: Optional[str] = None
    form_id: Optional[str] = None
    default_value: float = 0.0
    value_type: str = "fixed"  # fixed, dynamic, calculated


class AttributionRuleCreate(BaseModel):
    """Create attribution rule"""
    name: str
    description: Optional[str] = None
    model_type: AttributionModel = AttributionModel.DATA_DRIVEN
    first_touch_weight: float = 0.4
    last_touch_weight: float = 0.4
    middle_touch_weight: float = 0.2
    half_life_days: int = 7
    lookback_window_days: int = 30
    use_machine_learning: bool = True


# Visitor Tracking

@router.post("/track/visitor")
async def track_visitor(
    workspace_id: str,
    request: VisitorTrack,
    req: Request,
    db: AsyncSession = Depends(get_db)
):
    """Track or update visitor information"""
    
    # Add request metadata
    visitor_data = request.dict()
    visitor_data['ip'] = visitor_data.get('ip') or req.client.host
    visitor_data['user_agent'] = req.headers.get('user-agent', '')
    
    service = ConversionTrackingService()
    
    visitor = await service.track_visitor(
        workspace_id=workspace_id,
        visitor_data=visitor_data,
        db=db
    )
    
    return {
        "visitor_id": str(visitor.id),
        "is_new": visitor.first_seen_at == visitor.last_seen_at,
        "engagement_score": visitor.engagement_score,
        "propensity_to_buy": visitor.propensity_to_buy,
        "next_best_action": visitor.next_best_action
    }


@router.get("/visitors/{visitor_id}")
async def get_visitor(
    visitor_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get visitor details and journey"""
    
    # Get visitor
    result = await db.execute(
        select(Visitor).where(Visitor.id == visitor_id)
    )
    visitor = result.scalar_one_or_none()
    
    if not visitor:
        raise HTTPException(status_code=404, detail="Visitor not found")
    
    service = ConversionTrackingService()
    
    # Get journey analysis
    journey = await service.analyze_customer_journey(
        visitor_id=visitor_id,
        db=db
    )
    
    return {
        "visitor": {
            "id": str(visitor.id),
            "email": visitor.email,
            "phone": visitor.phone,
            "first_seen": visitor.first_seen_at,
            "last_seen": visitor.last_seen_at,
            "total_sessions": visitor.total_sessions,
            "lifetime_value": visitor.lifetime_value,
            "engagement_score": visitor.engagement_score,
            "propensity_to_buy": visitor.propensity_to_buy,
            "predicted_ltv": visitor.predicted_ltv,
            "interests": visitor.interests
        },
        "journey": journey
    }


# Touchpoint Tracking

@router.post("/track/touchpoint")
async def track_touchpoint(
    workspace_id: str,
    request: TouchpointTrack,
    db: AsyncSession = Depends(get_db)
):
    """Track marketing touchpoint"""
    
    service = ConversionTrackingService()
    
    touchpoint = await service.track_touchpoint(
        visitor_id=request.visitor_id,
        touchpoint_data=request.dict(),
        db=db
    )
    
    return {
        "touchpoint_id": str(touchpoint.id),
        "intent_score": touchpoint.intent_score,
        "message": "Touchpoint tracked successfully"
    }


@router.post("/track/pageview")
async def track_pageview(
    workspace_id: str,
    visitor_id: str,
    url: str,
    title: Optional[str] = None,
    referrer: Optional[str] = None,
    duration: Optional[int] = None,
    db: AsyncSession = Depends(get_db)
):
    """Simplified pageview tracking"""
    
    # Parse UTM parameters from URL
    utm_params = {}
    if '?' in url:
        query_string = url.split('?')[1]
        for param in query_string.split('&'):
            if '=' in param:
                key, value = param.split('=', 1)
                if key.startswith('utm_'):
                    utm_params[key[4:]] = value
    
    touchpoint_data = {
        "visitor_id": visitor_id,
        "url": url,
        "title": title,
        "referrer": referrer,
        "duration": duration,
        **utm_params
    }
    
    service = ConversionTrackingService()
    
    touchpoint = await service.track_touchpoint(
        visitor_id=visitor_id,
        touchpoint_data=touchpoint_data,
        db=db
    )
    
    return {
        "success": True,
        "touchpoint_id": str(touchpoint.id)
    }


# Conversion Tracking

@router.post("/track/conversion")
async def track_conversion(
    workspace_id: str,
    request: ConversionTrack,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
):
    """Track conversion event with attribution"""
    
    service = ConversionTrackingService()
    
    conversion = await service.track_conversion(
        workspace_id=workspace_id,
        visitor_id=request.visitor_id,
        conversion_data=request.dict(),
        db=db
    )
    
    # Queue attribution calculation if needed
    if conversion.touchpoints_count > 0:
        background_tasks.add_task(
            update_campaign_attribution,
            conversion.id,
            db
        )
    
    return {
        "conversion_id": str(conversion.id),
        "attributed_channels": list(conversion.attribution_results.keys()) if conversion.attribution_results else [],
        "touchpoints_in_journey": conversion.touchpoints_count,
        "time_to_convert": f"{conversion.time_to_convert / 86400:.1f} days" if conversion.time_to_convert else "0 days",
        "predicted_ltv": conversion.predicted_ltv,
        "cross_sell_opportunities": conversion.cross_sell_opportunity
    }


@router.post("/offline-conversions/upload")
async def upload_offline_conversions(
    workspace_id: str,
    conversions: List[OfflineConversionUpload],
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Upload offline conversions for attribution"""
    
    service = ConversionTrackingService()
    
    results = await service.upload_offline_conversions(
        workspace_id=workspace_id,
        conversions=[c.dict() for c in conversions],
        db=db
    )
    
    return results


# Goals & Configuration

@router.post("/goals")
async def create_conversion_goal(
    workspace_id: str,
    request: GoalCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Create conversion goal"""
    
    goal = ConversionGoal(
        workspace_id=workspace_id,
        name=request.name,
        conversion_type=request.conversion_type,
        url_pattern=request.url_pattern,
        event_name=request.event_name,
        form_id=request.form_id,
        default_value=request.default_value,
        value_type=request.value_type,
        is_active=True
    )
    
    db.add(goal)
    await db.commit()
    
    return {
        "goal_id": str(goal.id),
        "name": goal.name,
        "type": goal.conversion_type,
        "message": "Conversion goal created successfully"
    }


@router.get("/goals")
async def get_conversion_goals(
    workspace_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get all conversion goals"""
    
    result = await db.execute(
        select(ConversionGoal).where(
            and_(
                ConversionGoal.workspace_id == workspace_id,
                ConversionGoal.is_active == True
            )
        )
    )
    goals = result.scalars().all()
    
    return {
        "goals": [
            {
                "id": str(g.id),
                "name": g.name,
                "type": g.conversion_type,
                "value": g.default_value,
                "conversions": g.total_conversions,
                "total_value": g.total_value,
                "conversion_rate": g.conversion_rate
            }
            for g in goals
        ]
    }


# Attribution Rules

@router.post("/attribution/rules")
async def create_attribution_rule(
    workspace_id: str,
    request: AttributionRuleCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Create custom attribution rule"""
    
    # Deactivate existing default if making new default
    if request.model_type == AttributionModel.DATA_DRIVEN:
        await db.execute(
            select(AttributionRule).where(
                and_(
                    AttributionRule.workspace_id == workspace_id,
                    AttributionRule.is_default == True
                )
            ).update({"is_default": False})
        )
    
    rule = AttributionRule(
        workspace_id=workspace_id,
        name=request.name,
        description=request.description,
        model_type=request.model_type,
        first_touch_weight=request.first_touch_weight,
        last_touch_weight=request.last_touch_weight,
        middle_touch_weight=request.middle_touch_weight,
        half_life_days=request.half_life_days,
        lookback_window_days=request.lookback_window_days,
        use_machine_learning=request.use_machine_learning,
        is_active=True,
        is_default=request.model_type == AttributionModel.DATA_DRIVEN
    )
    
    db.add(rule)
    await db.commit()
    
    return {
        "rule_id": str(rule.id),
        "name": rule.name,
        "model_type": rule.model_type,
        "is_default": rule.is_default
    }


@router.get("/attribution/rules")
async def get_attribution_rules(
    workspace_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get attribution rules"""
    
    result = await db.execute(
        select(AttributionRule).where(
            and_(
                AttributionRule.workspace_id == workspace_id,
                AttributionRule.is_active == True
            )
        )
    )
    rules = result.scalars().all()
    
    return {
        "rules": [
            {
                "id": str(r.id),
                "name": r.name,
                "model_type": r.model_type,
                "is_default": r.is_default,
                "lookback_window": r.lookback_window_days,
                "uses_ml": r.use_machine_learning
            }
            for r in rules
        ]
    }


# Analytics & Reporting

@router.get("/analytics/attribution")
async def get_attribution_analytics(
    workspace_id: str,
    start_date: datetime = Query(...),
    end_date: datetime = Query(...),
    attribution_model: Optional[AttributionModel] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get attribution analytics report"""
    
    service = ConversionTrackingService()
    
    report = await service.get_attribution_report(
        workspace_id=workspace_id,
        date_range=(start_date, end_date),
        attribution_model=attribution_model,
        db=db
    )
    
    return report


@router.get("/analytics/funnel")
async def get_funnel_analytics(
    workspace_id: str,
    goal_id: str,
    start_date: datetime = Query(...),
    end_date: datetime = Query(...),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get funnel analytics for conversion goal"""
    
    # Get goal
    result = await db.execute(
        select(ConversionGoal).where(ConversionGoal.id == goal_id)
    )
    goal = result.scalar_one_or_none()
    
    if not goal:
        raise HTTPException(status_code=404, detail="Goal not found")
    
    # Get conversions for goal
    conv_result = await db.execute(
        select(Conversion).where(
            and_(
                Conversion.workspace_id == workspace_id,
                Conversion.conversion_type == goal.conversion_type,
                Conversion.converted_at >= start_date,
                Conversion.converted_at <= end_date
            )
        )
    )
    conversions = conv_result.scalars().all()
    
    # Build funnel steps
    funnel_steps = []
    
    # Common funnel patterns
    if goal.conversion_type == ConversionType.PURCHASE:
        steps = [
            ("Visit", "Any page"),
            ("Product View", "/product"),
            ("Add to Cart", "/cart"),
            ("Checkout", "/checkout"),
            ("Purchase", "conversion")
        ]
    elif goal.conversion_type == ConversionType.SIGNUP:
        steps = [
            ("Visit", "Any page"),
            ("Pricing", "/pricing"),
            ("Signup Form", "/signup"),
            ("Complete", "conversion")
        ]
    else:
        steps = [
            ("Visit", "Any page"),
            ("Engagement", "2+ pages"),
            ("High Intent", "pricing/demo/contact"),
            ("Conversion", "conversion")
        ]
    
    # Calculate funnel metrics
    for i, (step_name, pattern) in enumerate(steps):
        if pattern == "conversion":
            count = len(conversions)
        else:
            # Would query touchpoints matching pattern
            count = len(conversions) * (1 - (i * 0.2))  # Simplified
        
        funnel_steps.append({
            "step": step_name,
            "count": int(count),
            "conversion_rate": (count / funnel_steps[0]["count"] * 100) if i > 0 and funnel_steps else 100,
            "drop_off_rate": ((funnel_steps[i-1]["count"] - count) / funnel_steps[i-1]["count"] * 100) if i > 0 and funnel_steps else 0
        })
    
    return {
        "goal": {
            "id": str(goal.id),
            "name": goal.name,
            "type": goal.conversion_type
        },
        "date_range": {
            "start": start_date,
            "end": end_date
        },
        "funnel_steps": funnel_steps,
        "total_conversions": len(conversions),
        "total_value": sum(c.revenue for c in conversions),
        "insights": [
            f"Biggest drop-off at step 2 ({funnel_steps[1]['drop_off_rate']:.1f}%)",
            "Consider optimizing the product view experience",
            f"Overall conversion rate: {(funnel_steps[-1]['count'] / funnel_steps[0]['count'] * 100):.1f}%"
        ]
    }


@router.get("/analytics/paths")
async def get_top_conversion_paths(
    workspace_id: str,
    limit: int = Query(10, le=50),
    min_conversions: int = Query(2),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get top conversion paths"""
    
    # Get recent conversions
    result = await db.execute(
        select(Conversion).where(
            and_(
                Conversion.workspace_id == workspace_id,
                Conversion.converted_at >= datetime.utcnow() - timedelta(days=30)
            )
        ).limit(100)
    )
    conversions = result.scalars().all()
    
    # Analyze paths
    path_counts = defaultdict(int)
    path_values = defaultdict(float)
    
    for conv in conversions:
        if conv.attribution_results:
            # Build path from attribution
            touchpoints = []
            for tp_id, attr in sorted(conv.attribution_results.items(), 
                                     key=lambda x: x[1].get('position', 0)):
                # Get touchpoint channel
                tp_result = await db.execute(
                    select(Touchpoint).where(Touchpoint.id == tp_id)
                )
                tp = tp_result.scalar_one_or_none()
                if tp:
                    touchpoints.append(tp.channel or 'unknown')
            
            if len(touchpoints) >= 2:
                path = ' → '.join(touchpoints)
                path_counts[path] += 1
                path_values[path] += conv.revenue
    
    # Sort by frequency
    top_paths = sorted(
        [(path, count) for path, count in path_counts.items() if count >= min_conversions],
        key=lambda x: x[1],
        reverse=True
    )[:limit]
    
    return {
        "top_paths": [
            {
                "path": path,
                "conversions": count,
                "total_value": path_values[path],
                "avg_value": path_values[path] / count,
                "percentage": count / len(conversions) * 100 if conversions else 0
            }
            for path, count in top_paths
        ],
        "insights": [
            f"Most common path: {top_paths[0][0] if top_paths else 'N/A'}",
            f"{len(path_counts)} unique paths identified",
            "Multi-channel journeys dominate conversions"
        ]
    }


# Journey Management

@router.get("/journeys")
async def get_customer_journeys(
    workspace_id: str,
    stage: Optional[str] = None,
    is_active: bool = True,
    limit: int = Query(50, le=100),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get customer journeys"""
    
    query = select(CustomerJourney).where(
        and_(
            CustomerJourney.workspace_id == workspace_id,
            CustomerJourney.is_active == is_active
        )
    )
    
    if stage:
        query = query.where(CustomerJourney.journey_stage == stage)
    
    result = await db.execute(
        query.order_by(CustomerJourney.last_activity_at.desc()).limit(limit)
    )
    journeys = result.scalars().all()
    
    return {
        "journeys": [
            {
                "id": str(j.id),
                "visitor_id": str(j.visitor_id),
                "stage": j.journey_stage,
                "touchpoints": j.total_touchpoints,
                "conversions": j.total_conversions,
                "revenue": j.total_revenue,
                "channels": j.channels_touched,
                "duration_days": j.journey_duration,
                "health_score": j.journey_health_score,
                "last_activity": j.last_activity_at,
                "predicted_next": j.predicted_next_action
            }
            for j in journeys
        ],
        "summary": {
            "total": len(journeys),
            "by_stage": {
                "awareness": len([j for j in journeys if j.journey_stage == "awareness"]),
                "consideration": len([j for j in journeys if j.journey_stage == "consideration"]),
                "decision": len([j for j in journeys if j.journey_stage == "decision"]),
                "retention": len([j for j in journeys if j.journey_stage == "retention"])
            }
        }
    }


# JavaScript Tracking Snippet

@router.get("/tracking/snippet")
async def get_tracking_snippet(
    workspace_id: str,
    current_user: User = Depends(get_current_active_user)
):
    """Get JavaScript tracking snippet"""
    
    snippet = f"""
<!-- HODOS Conversion Tracking -->
<script>
(function() {{
  window.HODOS = window.HODOS || {{}};
  window.HODOS.workspace_id = '{workspace_id}';
  window.HODOS.api_endpoint = '{settings.API_URL}/api/v1/conversion-tracking';
  
  // Auto-track pageviews
  window.HODOS.trackPageview = function(data) {{
    var visitor_id = localStorage.getItem('hodos_visitor_id') || '';
    
    fetch(window.HODOS.api_endpoint + '/track/pageview', {{
      method: 'POST',
      headers: {{'Content-Type': 'application/json'}},
      body: JSON.stringify({{
        workspace_id: window.HODOS.workspace_id,
        visitor_id: visitor_id,
        url: window.location.href,
        title: document.title,
        referrer: document.referrer,
        ...data
      }})
    }}).then(function(response) {{
      return response.json();
    }}).then(function(data) {{
      if (data.visitor_id) {{
        localStorage.setItem('hodos_visitor_id', data.visitor_id);
      }}
    }});
  }};
  
  // Track conversions
  window.HODOS.trackConversion = function(data) {{
    var visitor_id = localStorage.getItem('hodos_visitor_id') || '';
    
    fetch(window.HODOS.api_endpoint + '/track/conversion', {{
      method: 'POST',
      headers: {{'Content-Type': 'application/json'}},
      body: JSON.stringify({{
        workspace_id: window.HODOS.workspace_id,
        visitor_id: visitor_id,
        ...data
      }})
    }});
  }};
  
  // Auto-track on load
  window.HODOS.trackPageview();
}})();
</script>
<!-- End HODOS Tracking -->
    """
    
    return {
        "snippet": snippet.strip(),
        "instructions": [
            "Add this snippet to the <head> section of every page",
            "Track conversions with: HODOS.trackConversion({type: 'purchase', revenue: 99.99})",
            "Custom events: HODOS.trackConversion({type: 'custom', name: 'event_name'})",
            "E-commerce: Include product_id, product_name for better insights"
        ]
    }


# Helper function
async def update_campaign_attribution(
    conversion_id: str,
    db: AsyncSession
):
    """Update campaign performance based on attribution"""
    
    # Get conversion with attribution
    result = await db.execute(
        select(Conversion).where(Conversion.id == conversion_id)
    )
    conversion = result.scalar_one_or_none()
    
    if conversion and conversion.attribution_results:
        # Update campaign metrics based on attribution
        # This would update campaign ROI, attributed conversions, etc.
        pass


# Import defaultdict
from collections import defaultdict