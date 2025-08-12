"""
Real-time Dashboard API
REST endpoints for real-time analytics dashboard
"""

from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_

from core.database import get_db
from core.auth import get_current_user
from core.cache import cache_endpoint
from models import User, Workspace, Campaign
from services.realtime_analytics_service import (
    realtime_analytics_service,
    MetricType,
    AggregationInterval,
    MetricUpdate
)
from loguru import logger


router = APIRouter(prefix="/api/realtime", tags=["Real-time Analytics"])


@router.get("/dashboard/{workspace_id}")
@cache_endpoint(ttl=30, vary_by=["user"])  # Short cache for real-time data
async def get_realtime_dashboard(
    workspace_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Get real-time dashboard data"""
    
    # Verify workspace access
    workspace = await db.get(Workspace, workspace_id)
    if not workspace or workspace.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    try:
        # Generate dashboard data
        dashboard_data = await realtime_analytics_service.generate_dashboard_data(
            workspace_id=workspace_id,
            db=db
        )
        
        return dashboard_data
        
    except Exception as e:
        logger.error(f"Error generating dashboard data: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to generate dashboard")


@router.get("/metrics/{workspace_id}")
async def get_realtime_metrics(
    workspace_id: str,
    metrics: List[str] = Query(["impressions", "clicks", "conversions", "spend"]),
    interval: str = Query("MINUTE", description="Aggregation interval"),
    duration: int = Query(3600, description="Duration in seconds"),
    campaign_id: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Get specific real-time metrics"""
    
    # Verify workspace access
    workspace = await db.get(Workspace, workspace_id)
    if not workspace or workspace.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    # Parse metric types
    metric_types = []
    for metric in metrics:
        try:
            metric_types.append(MetricType(metric))
        except ValueError:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid metric type: {metric}"
            )
    
    # Parse interval
    try:
        aggregation_interval = AggregationInterval[interval]
    except KeyError:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid interval: {interval}"
        )
    
    # Get metrics
    metrics_data = await realtime_analytics_service.get_real_time_metrics(
        workspace_id=workspace_id,
        campaign_id=campaign_id,
        metric_types=metric_types,
        interval=aggregation_interval,
        duration=duration
    )
    
    return metrics_data


@router.post("/track")
async def track_metric(
    workspace_id: str,
    metric: str,
    value: float,
    campaign_id: Optional[str] = None,
    metadata: Optional[Dict[str, Any]] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Track a metric update"""
    
    # Verify workspace access
    workspace = await db.get(Workspace, workspace_id)
    if not workspace or workspace.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    # Verify campaign access if specified
    if campaign_id:
        campaign = await db.get(Campaign, campaign_id)
        if not campaign or campaign.workspace_id != workspace_id:
            raise HTTPException(status_code=404, detail="Campaign not found")
    
    # Parse metric type
    try:
        metric_type = MetricType(metric)
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid metric type: {metric}"
        )
    
    # Create metric update
    update = MetricUpdate(
        workspace_id=workspace_id,
        campaign_id=campaign_id,
        metric_type=metric_type,
        value=value,
        timestamp=datetime.utcnow(),
        metadata=metadata
    )
    
    # Track the metric
    await realtime_analytics_service.track_metric(update)
    
    return {
        "status": "tracked",
        "metric": metric,
        "value": value,
        "timestamp": update.timestamp.isoformat()
    }


@router.get("/alerts/{workspace_id}")
async def get_active_alerts(
    workspace_id: str,
    limit: int = Query(10, ge=1, le=50),
    severity: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Get active alerts for workspace"""
    
    # Verify workspace access
    workspace = await db.get(Workspace, workspace_id)
    if not workspace or workspace.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    # Get alerts
    alerts = await realtime_analytics_service._get_active_alerts(workspace_id)
    
    # Filter by severity if specified
    if severity:
        alerts = [a for a in alerts if a["severity"] == severity]
    
    # Limit results
    alerts = alerts[:limit]
    
    return {
        "workspace_id": workspace_id,
        "total": len(alerts),
        "alerts": alerts
    }


@router.get("/campaigns/{workspace_id}/performance")
async def get_campaign_performance(
    workspace_id: str,
    limit: int = Query(10, ge=1, le=50),
    sort_by: str = Query("roas", description="Metric to sort by"),
    order: str = Query("desc", description="Sort order"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Get real-time campaign performance ranking"""
    
    # Verify workspace access
    workspace = await db.get(Workspace, workspace_id)
    if not workspace or workspace.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    # Get active campaigns
    result = await db.execute(
        select(Campaign).where(
            and_(
                Campaign.workspace_id == workspace_id,
                Campaign.status == "active"
            )
        )
    )
    campaigns = result.scalars().all()
    
    # Get metrics for each campaign
    campaign_metrics = []
    for campaign in campaigns:
        metrics = await realtime_analytics_service._get_campaign_metrics(
            str(campaign.id)
        )
        
        campaign_metrics.append({
            "id": str(campaign.id),
            "name": campaign.name,
            "platform": campaign.platform,
            "metrics": metrics
        })
    
    # Sort campaigns
    if sort_by in ["impressions", "clicks", "conversions", "spend", "ctr", "cpc", "cpa", "roas"]:
        reverse = order == "desc"
        campaign_metrics.sort(
            key=lambda x: x["metrics"].get(sort_by, 0),
            reverse=reverse
        )
    
    # Limit results
    campaign_metrics = campaign_metrics[:limit]
    
    return {
        "workspace_id": workspace_id,
        "total": len(campaigns),
        "campaigns": campaign_metrics,
        "sort_by": sort_by,
        "order": order
    }


@router.get("/trends/{workspace_id}")
async def get_metric_trends(
    workspace_id: str,
    metrics: List[str] = Query(["conversions", "ctr", "cpc"]),
    period: str = Query("hour", description="Comparison period"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Get metric trends and changes"""
    
    # Verify workspace access
    workspace = await db.get(Workspace, workspace_id)
    if not workspace or workspace.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    # Get trending metrics
    trending = await realtime_analytics_service._get_trending_metrics(workspace_id)
    
    # Filter by requested metrics
    if metrics:
        trending = [t for t in trending if t["metric"] in metrics]
    
    return {
        "workspace_id": workspace_id,
        "period": period,
        "trends": trending,
        "timestamp": datetime.utcnow().isoformat()
    }


@router.post("/simulate/{workspace_id}")
async def simulate_activity(
    workspace_id: str,
    duration: int = Query(60, description="Simulation duration in seconds"),
    campaigns: int = Query(5, description="Number of campaigns to simulate"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Simulate real-time activity for testing"""
    
    # Admin only
    if not current_user.is_superuser:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    # Verify workspace
    workspace = await db.get(Workspace, workspace_id)
    if not workspace:
        raise HTTPException(status_code=404, detail="Workspace not found")
    
    # Get campaigns
    result = await db.execute(
        select(Campaign).where(
            Campaign.workspace_id == workspace_id
        ).limit(campaigns)
    )
    campaign_list = result.scalars().all()
    
    if not campaign_list:
        raise HTTPException(status_code=400, detail="No campaigns found")
    
    # Start simulation
    import asyncio
    import random
    
    async def simulate():
        end_time = datetime.utcnow() + timedelta(seconds=duration)
        
        while datetime.utcnow() < end_time:
            # Random campaign
            campaign = random.choice(campaign_list)
            
            # Generate random metrics
            metrics = {
                MetricType.IMPRESSIONS: random.randint(100, 1000),
                MetricType.CLICKS: random.randint(5, 50),
                MetricType.CONVERSIONS: random.randint(0, 5),
                MetricType.SPEND: round(random.uniform(10, 100), 2)
            }
            
            # Track each metric
            for metric_type, value in metrics.items():
                update = MetricUpdate(
                    workspace_id=workspace_id,
                    campaign_id=str(campaign.id),
                    metric_type=metric_type,
                    value=value,
                    timestamp=datetime.utcnow(),
                    metadata={"simulated": True}
                )
                
                await realtime_analytics_service.track_metric(update)
            
            # Wait 1-3 seconds
            await asyncio.sleep(random.uniform(1, 3))
    
    # Run simulation in background
    asyncio.create_task(simulate())
    
    return {
        "status": "simulation_started",
        "workspace_id": workspace_id,
        "duration": duration,
        "campaigns": len(campaign_list),
        "end_time": (datetime.utcnow() + timedelta(seconds=duration)).isoformat()
    }