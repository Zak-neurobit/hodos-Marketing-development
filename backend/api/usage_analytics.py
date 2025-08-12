"""
Usage Analytics API endpoints
"""

from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger

from core.database import get_db
from core.auth import get_current_user
from core.cache import cache_endpoint
from core.rate_limiter import rate_limiter, RateLimitTier
from models import User, Workspace
from services.usage_analytics_service import (
    usage_analytics_service,
    UsageMetric,
    UsagePeriod
)


router = APIRouter(prefix="/api/v1/usage")


@router.get("/summary/{workspace_id}")
@cache_endpoint(ttl=300, vary_by=["user", "period"])
async def get_usage_summary(
    workspace_id: str,
    period: UsagePeriod = Query(UsagePeriod.DAILY, description="Aggregation period"),
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    metrics: Optional[List[UsageMetric]] = Query(None, description="Specific metrics to include"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Get usage summary for a workspace"""
    
    # Verify workspace access
    workspace = await db.get(Workspace, workspace_id)
    if not workspace or workspace.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    try:
        summary = await usage_analytics_service.get_usage_summary(
            workspace_id=workspace_id,
            period=period,
            start_date=start_date,
            end_date=end_date,
            metrics=metrics
        )
        
        return summary
        
    except Exception as e:
        logger.error(f"Error getting usage summary: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get usage summary")


@router.get("/trends/{workspace_id}")
@cache_endpoint(ttl=600, vary_by=["user", "metric"])
async def get_usage_trends(
    workspace_id: str,
    metric: UsageMetric,
    period: UsagePeriod = Query(UsagePeriod.DAILY, description="Aggregation period"),
    lookback_days: int = Query(30, ge=1, le=365, description="Number of days to analyze"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Get usage trends for a specific metric"""
    
    # Verify workspace access
    workspace = await db.get(Workspace, workspace_id)
    if not workspace or workspace.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    try:
        trends = await usage_analytics_service.get_usage_trends(
            workspace_id=workspace_id,
            metric=metric,
            period=period,
            lookback_days=lookback_days
        )
        
        return trends
        
    except Exception as e:
        logger.error(f"Error getting usage trends: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get usage trends")


@router.get("/breakdown/{workspace_id}")
@cache_endpoint(ttl=300, vary_by=["user", "group_by"])
async def get_usage_breakdown(
    workspace_id: str,
    group_by: str = Query("endpoint", description="Dimension to group by (endpoint, metric, time)"),
    period: UsagePeriod = Query(UsagePeriod.DAILY, description="Aggregation period"),
    limit: int = Query(10, ge=1, le=50, description="Number of top items to return"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Get usage breakdown by various dimensions"""
    
    # Verify workspace access
    workspace = await db.get(Workspace, workspace_id)
    if not workspace or workspace.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    if group_by not in ["endpoint", "metric", "time"]:
        raise HTTPException(status_code=400, detail="Invalid group_by parameter")
    
    try:
        breakdown = await usage_analytics_service.get_usage_breakdown(
            workspace_id=workspace_id,
            group_by=group_by,
            period=period,
            limit=limit
        )
        
        return breakdown
        
    except Exception as e:
        logger.error(f"Error getting usage breakdown: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get usage breakdown")


@router.get("/alerts/{workspace_id}")
async def get_usage_alerts(
    workspace_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Get usage alerts and anomalies"""
    
    # Verify workspace access
    workspace = await db.get(Workspace, workspace_id)
    if not workspace or workspace.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    try:
        alerts = await usage_analytics_service.get_usage_alerts(workspace_id)
        
        return {
            "workspace_id": workspace_id,
            "alerts": alerts,
            "total": len(alerts),
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error getting usage alerts: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get usage alerts")


@router.get("/export/{workspace_id}")
async def export_usage_data(
    workspace_id: str,
    format: str = Query("csv", description="Export format (csv, json)"),
    period: UsagePeriod = Query(UsagePeriod.DAILY, description="Aggregation period"),
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Response:
    """Export usage data in various formats"""
    
    # Verify workspace access
    workspace = await db.get(Workspace, workspace_id)
    if not workspace or workspace.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    if format not in ["csv", "json"]:
        raise HTTPException(status_code=400, detail="Invalid format parameter")
    
    try:
        data = await usage_analytics_service.export_usage_data(
            workspace_id=workspace_id,
            format=format,
            period=period,
            start_date=start_date,
            end_date=end_date
        )
        
        if format == "csv":
            media_type = "text/csv"
            filename = f"usage_data_{workspace_id}_{datetime.utcnow().strftime('%Y%m%d')}.csv"
        else:
            media_type = "application/json"
            filename = f"usage_data_{workspace_id}_{datetime.utcnow().strftime('%Y%m%d')}.json"
        
        return Response(
            content=data,
            media_type=media_type,
            headers={
                "Content-Disposition": f"attachment; filename={filename}"
            }
        )
        
    except Exception as e:
        logger.error(f"Error exporting usage data: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to export usage data")


@router.get("/rate-limits")
async def get_rate_limits(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Get current rate limit status for the authenticated user"""
    
    # Determine user's tier (simplified - should be from subscription)
    tier = RateLimitTier.FREE
    if current_user.is_superuser:
        tier = RateLimitTier.ENTERPRISE
    
    # Get user key
    user_key = f"user:{current_user.id}"
    
    try:
        limits = await rate_limiter.get_current_limits(user_key, tier)
        
        # Add usage analytics
        analytics = await rate_limiter.get_usage_analytics(user_key, "day")
        
        return {
            "user_id": str(current_user.id),
            "tier": tier.value,
            "limits": limits,
            "analytics": analytics
        }
        
    except Exception as e:
        logger.error(f"Error getting rate limits: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get rate limits")


@router.get("/metrics")
async def list_usage_metrics() -> Dict[str, Any]:
    """List all available usage metrics"""
    
    metrics = []
    for metric in UsageMetric:
        metrics.append({
            "name": metric.value,
            "description": metric.name.replace("_", " ").title(),
            "unit": _get_metric_unit(metric)
        })
    
    return {
        "metrics": metrics,
        "total": len(metrics)
    }


@router.get("/periods")
async def list_aggregation_periods() -> Dict[str, Any]:
    """List all available aggregation periods"""
    
    periods = []
    for period in UsagePeriod:
        periods.append({
            "name": period.value,
            "description": period.name.title(),
            "retention_days": usage_analytics_service.retention_days.get(period, 0)
        })
    
    return {
        "periods": periods,
        "total": len(periods)
    }


@router.post("/track")
async def track_custom_usage(
    workspace_id: str,
    metric: UsageMetric,
    value: float,
    metadata: Optional[Dict[str, Any]] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Track custom usage metrics (admin only)"""
    
    # Admin only endpoint
    if not current_user.is_superuser:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    # Verify workspace exists
    workspace = await db.get(Workspace, workspace_id)
    if not workspace:
        raise HTTPException(status_code=404, detail="Workspace not found")
    
    try:
        await usage_analytics_service.track_usage(
            workspace_id=workspace_id,
            metric=metric,
            value=value,
            metadata=metadata
        )
        
        return {
            "status": "tracked",
            "workspace_id": workspace_id,
            "metric": metric.value,
            "value": value,
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error tracking usage: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to track usage")


def _get_metric_unit(metric: UsageMetric) -> str:
    """Get the unit for a metric"""
    
    units = {
        UsageMetric.API_CALLS: "requests",
        UsageMetric.AI_REQUESTS: "requests",
        UsageMetric.ML_PREDICTIONS: "predictions",
        UsageMetric.WEBHOOK_DELIVERIES: "deliveries",
        UsageMetric.STORAGE_BYTES: "bytes",
        UsageMetric.BANDWIDTH_BYTES: "bytes",
        UsageMetric.COMPUTE_SECONDS: "seconds",
        UsageMetric.CAMPAIGNS_ACTIVE: "campaigns",
        UsageMetric.EMAILS_SENT: "emails",
        UsageMetric.SMS_SENT: "messages"
    }
    
    return units.get(metric, "units")