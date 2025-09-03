"""Analytics Dashboard API for HODOS Marketing.

Provides comprehensive real-time analytics endpoints for the dashboard interface.
"""

from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    WebSocket,
    WebSocketDisconnect,
)
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from api.auth import get_current_user
from core.analytics_engine import analytics_engine
from core.cache import cache_endpoint
from core.data_aggregator import data_aggregator
from core.database import get_db
from core.realtime_analytics import connection_manager
from core.websocket import WebSocketAuth
from models.user import User

router = APIRouter(prefix="/dashboard", tags=["analytics_dashboard"])


class DashboardOverview(BaseModel):
    """Main dashboard overview data."""

    total_campaigns: int
    active_campaigns: int
    total_impressions: int
    total_clicks: int
    total_conversions: int
    total_spend: float
    total_revenue: float
    average_ctr: float
    average_cpc: float
    average_roas: float
    period_comparison: dict[str, Any]
    top_campaigns: list[dict[str, Any]]
    alerts_count: int


class CampaignRealtimeData(BaseModel):
    """Real-time campaign data."""

    campaign_id: str
    campaign_name: str
    status: str
    current_metrics: dict[str, Any]
    hourly_trends: list[dict[str, Any]]
    performance_alerts: list[dict[str, Any]]
    predicted_metrics: dict[str, Any]


class FunnelVisualization(BaseModel):
    """Conversion funnel visualization data."""

    funnel_id: str
    stages: list[dict[str, Any]]
    conversion_rates: list[float]
    drop_off_points: list[dict[str, Any]]
    optimization_suggestions: list[str]


class HeatmapData(BaseModel):
    """Activity heatmap data."""

    time_periods: list[str]
    metrics: list[dict[str, Any]]
    intensity_matrix: list[list[float]]
    peak_hours: list[str]
    recommendations: list[str]


class AlertSummary(BaseModel):
    """Real-time alerts and anomalies."""

    critical_alerts: list[dict[str, Any]]
    warnings: list[dict[str, Any]]
    performance_anomalies: list[dict[str, Any]]
    system_notifications: list[dict[str, Any]]


@router.get("/overview", response_model=DashboardOverview)
@cache_endpoint(ttl=180, vary_by=["user", "query"])  # Cache for 3 minutes
async def get_dashboard_overview(
    workspace_id: UUID,
    period: str = Query("7d", regex="^(1d|7d|30d|90d)$"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get main dashboard overview with key metrics."""
    # Validate workspace access
    if not await _check_workspace_access(workspace_id, current_user, db):
        raise HTTPException(status_code=403, detail="Access denied to workspace")

    # Calculate date range
    days = {"1d": 1, "7d": 7, "30d": 30, "90d": 90}[period]
    end_date = datetime.now(UTC)
    start_date = end_date - timedelta(days=days)

    # Get workspace metrics
    current_metrics = await analytics_engine.calculate_workspace_metrics(
        str(workspace_id),
        start_date,
        end_date,
        db,
    )

    # Get previous period for comparison
    prev_start = start_date - timedelta(days=days)
    prev_end = start_date
    previous_metrics = await analytics_engine.calculate_workspace_metrics(
        str(workspace_id),
        prev_start,
        prev_end,
        db,
    )

    # Calculate period comparison
    period_comparison = _calculate_period_comparison(current_metrics, previous_metrics)

    # Get top performing campaigns
    top_campaigns = await _get_top_campaigns(
        str(workspace_id),
        start_date,
        end_date,
        db,
    )

    # Get alerts count
    alerts = await _get_workspace_alerts(str(workspace_id), db)
    alerts_count = len([a for a in alerts if a.get("severity") in ["high", "critical"]])

    # Count active campaigns (simulated)
    total_campaigns = 15  # Would query from database
    active_campaigns = 12

    return DashboardOverview(
        total_campaigns=total_campaigns,
        active_campaigns=active_campaigns,
        total_impressions=current_metrics.impressions,
        total_clicks=current_metrics.clicks,
        total_conversions=current_metrics.conversions,
        total_spend=current_metrics.spend,
        total_revenue=current_metrics.revenue,
        average_ctr=current_metrics.ctr,
        average_cpc=current_metrics.cpc,
        average_roas=current_metrics.roas,
        period_comparison=period_comparison,
        top_campaigns=top_campaigns,
        alerts_count=alerts_count,
    )


@router.get("/campaigns/{campaign_id}/realtime", response_model=CampaignRealtimeData)
@cache_endpoint(ttl=60, vary_by=["user"])  # Cache for 1 minute
async def get_campaign_realtime_data(
    campaign_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get real-time campaign performance data."""
    # Validate campaign access
    if not await _check_campaign_access(campaign_id, current_user, db):
        raise HTTPException(status_code=403, detail="Access denied to campaign")

    # Get current metrics
    end_date = datetime.now(UTC)
    start_date = end_date - timedelta(days=1)  # Last 24 hours

    current_metrics = await analytics_engine.calculate_campaign_metrics(
        str(campaign_id),
        start_date,
        end_date,
        db,
    )

    # Get hourly trends
    hourly_trends = await data_aggregator.get_hourly_trends(
        str(campaign_id),
        start_date,
        end_date,
        db,
    )

    # Get performance alerts
    performance_alerts = await analytics_engine.detect_performance_anomalies(
        str(campaign_id),  # Using campaign_id as workspace_id for demo
        "impressions",
        30,
        db,
    )

    # Get predictive metrics
    predicted_metrics = await analytics_engine.generate_predictive_metrics(
        str(campaign_id),
        7,  # 7-day forecast
        db,
    )

    return CampaignRealtimeData(
        campaign_id=str(campaign_id),
        campaign_name=f"Campaign {campaign_id}",  # Would fetch from database
        status="active",
        current_metrics=current_metrics.model_dump(),
        hourly_trends=hourly_trends,
        performance_alerts=[
            {
                "type": "anomaly",
                "message": f"Unusual {alert['metric_type']} detected",
                "severity": alert["severity"],
                "data": alert,
            }
            for alert in performance_alerts
        ],
        predicted_metrics=predicted_metrics.model_dump(),
    )


@router.get("/funnel/{funnel_id}", response_model=FunnelVisualization)
@cache_endpoint(ttl=600, vary_by=["user"])  # Cache for 10 minutes
async def get_conversion_funnel(
    funnel_id: UUID,
    workspace_id: UUID = Query(...),
    period: str = Query(default="30d", regex="^(7d|30d|90d)$"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get conversion funnel visualization data."""
    # Validate access
    if not await _check_workspace_access(workspace_id, current_user, db):
        raise HTTPException(status_code=403, detail="Access denied to workspace")

    # Calculate date range
    days = {"7d": 7, "30d": 30, "90d": 90}[period]
    end_date = datetime.now(UTC)
    start_date = end_date - timedelta(days=days)

    # Get funnel data
    funnel_stages = await analytics_engine.analyze_conversion_funnel(
        str(workspace_id),
        start_date,
        end_date,
        db,
    )

    # Convert to visualization format
    stages = [
        {
            "name": stage.stage,
            "users": stage.users,
            "conversion_rate": stage.conversion_rate,
            "drop_off_rate": stage.drop_off_rate,
        }
        for stage in funnel_stages
    ]

    conversion_rates = [stage.conversion_rate for stage in funnel_stages[1:]]

    # Identify major drop-off points
    drop_off_points = []
    for _i, stage in enumerate(funnel_stages[1:], 1):
        if stage.drop_off_rate > 50:  # Major drop-off threshold
            drop_off_points.append(
                {
                    "stage": stage.stage,
                    "drop_off_rate": stage.drop_off_rate,
                    "impact": "high" if stage.drop_off_rate > 70 else "medium",
                },
            )

    # Generate optimization suggestions
    optimization_suggestions = _generate_funnel_suggestions(funnel_stages)

    return FunnelVisualization(
        funnel_id=str(funnel_id),
        stages=stages,
        conversion_rates=conversion_rates,
        drop_off_points=drop_off_points,
        optimization_suggestions=optimization_suggestions,
    )


@router.get("/heatmap", response_model=HeatmapData)
@cache_endpoint(ttl=900, vary_by=["user", "query"])  # Cache for 15 minutes
async def get_activity_heatmap(
    workspace_id: UUID,
    metric: str = Query(
        default="clicks",
        regex="^(impressions|clicks|conversions|spend)$",
    ),
    period: str = Query(default="7d", regex="^(7d|30d)$"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get activity heatmap data for time-based analysis."""
    # Validate access
    if not await _check_workspace_access(workspace_id, current_user, db):
        raise HTTPException(status_code=403, detail="Access denied to workspace")

    # Get heatmap data
    heatmap_data = await data_aggregator.generate_activity_heatmap(
        str(workspace_id),
        metric,
        period,
        db,
    )

    return heatmap_data


@router.get("/alerts", response_model=AlertSummary)
@cache_endpoint(ttl=120, vary_by=["user"])  # Cache for 2 minutes
async def get_dashboard_alerts(
    workspace_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get real-time alerts and anomalies."""
    # Validate access
    if not await _check_workspace_access(workspace_id, current_user, db):
        raise HTTPException(status_code=403, detail="Access denied to workspace")

    # Get various types of alerts
    alerts = await _get_workspace_alerts(str(workspace_id), db)
    anomalies = await _get_performance_anomalies(str(workspace_id), db)
    system_notifications = await _get_system_notifications(current_user.id, db)

    # Categorize alerts
    critical_alerts = [a for a in alerts if a.get("severity") == "critical"]
    warnings = [a for a in alerts if a.get("severity") in ["medium", "warning"]]

    return AlertSummary(
        critical_alerts=critical_alerts,
        warnings=warnings,
        performance_anomalies=anomalies,
        system_notifications=system_notifications,
    )


@router.websocket("/ws")
async def dashboard_websocket(
    websocket: WebSocket,
    workspace_id: str,
    auth: User = Depends(WebSocketAuth()),
):
    """WebSocket endpoint for real-time dashboard updates."""
    if not auth:
        return

    try:
        # Handle connection with retry logic
        await connection_manager.handle_connection_with_retry(
            websocket,
            workspace_id,
            str(auth.id),
        )

    except WebSocketDisconnect:
        pass
    except Exception as e:
        await websocket.close(code=1011, reason=f"Connection error: {e!s}")


@router.get("/export/{format}")
async def export_dashboard_data(
    format: str,
    workspace_id: UUID,
    start_date: datetime = Query(...),
    end_date: datetime = Query(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Export dashboard data in various formats (CSV, JSON, PDF)."""
    # Validate access
    if not await _check_workspace_access(workspace_id, current_user, db):
        raise HTTPException(status_code=403, detail="Access denied to workspace")

    if format not in ["csv", "json", "pdf"]:
        raise HTTPException(status_code=400, detail="Invalid export format")

    # Export data using data aggregator
    exported_data = await data_aggregator.export_analytics_data(
        str(workspace_id),
        start_date,
        end_date,
        format,
        db,
    )

    return exported_data


# Helper functions


async def _check_workspace_access(
    workspace_id: UUID,
    user: User,
    db: AsyncSession,
) -> bool:
    """Check if user has access to workspace."""
    # Simplified access check - in production, query workspace_members table
    return True


async def _check_campaign_access(
    campaign_id: UUID,
    user: User,
    db: AsyncSession,
) -> bool:
    """Check if user has access to campaign."""
    # Simplified access check - in production, query through workspace membership
    return True


def _calculate_period_comparison(
    current: Any,
    previous: Any,
) -> dict[str, Any]:
    """Calculate period-over-period comparison metrics."""
    if not previous or previous.impressions == 0:
        return {
            "impressions_change": 0,
            "clicks_change": 0,
            "conversions_change": 0,
            "spend_change": 0,
            "revenue_change": 0,
        }

    return {
        "impressions_change": round(
            ((current.impressions - previous.impressions) / previous.impressions * 100),
            2,
        ),
        "clicks_change": round(
            ((current.clicks - previous.clicks) / previous.clicks * 100),
            2,
        ),
        "conversions_change": round(
            ((current.conversions - previous.conversions) / previous.conversions * 100),
            2,
        ),
        "spend_change": round(
            ((current.spend - previous.spend) / previous.spend * 100),
            2,
        ),
        "revenue_change": round(
            ((current.revenue - previous.revenue) / previous.revenue * 100), 2
        ),
    }


async def _get_top_campaigns(
    workspace_id: str,
    start_date: datetime,
    end_date: datetime,
    db: AsyncSession,
) -> list[dict[str, Any]]:
    """Get top performing campaigns for workspace."""
    # Simulate top campaigns - in production, query and rank by performance
    return [
        {
            "campaign_id": "camp1",
            "name": "Google Ads - Brand",
            "roas": 4.2,
            "conversions": 45,
            "spend": 1200.0,
        },
        {
            "campaign_id": "camp2",
            "name": "Facebook - Lookalike",
            "roas": 3.8,
            "conversions": 38,
            "spend": 980.0,
        },
        {
            "campaign_id": "camp3",
            "name": "LinkedIn - B2B",
            "roas": 3.5,
            "conversions": 22,
            "spend": 750.0,
        },
    ]


async def _get_workspace_alerts(
    workspace_id: str,
    db: AsyncSession,
) -> list[dict[str, Any]]:
    """Get alerts for workspace."""
    # Simulate alerts - in production, query alerts table
    return [
        {
            "id": "alert1",
            "type": "performance_decline",
            "severity": "high",
            "message": "Campaign CTR dropped 25% in last 24h",
            "campaign_id": "camp1",
            "timestamp": datetime.now(UTC).isoformat(),
        },
        {
            "id": "alert2",
            "type": "budget_threshold",
            "severity": "warning",
            "message": "Daily budget 80% consumed",
            "campaign_id": "camp2",
            "timestamp": datetime.now(UTC).isoformat(),
        },
    ]


async def _get_performance_anomalies(
    workspace_id: str,
    db: AsyncSession,
) -> list[dict[str, Any]]:
    """Get performance anomalies for workspace."""
    # Get anomalies from analytics engine
    anomalies = await analytics_engine.detect_performance_anomalies(
        workspace_id,
        "clicks",
        30,
        db,
    )

    return [
        {
            "type": "anomaly",
            "metric": anomaly["metric_type"],
            "severity": anomaly["severity"],
            "description": f"Unusual {anomaly['metric_type']} pattern detected",
            "data": anomaly,
        }
        for anomaly in anomalies
    ]


async def _get_system_notifications(
    user_id: UUID,
    db: AsyncSession,
) -> list[dict[str, Any]]:
    """Get system notifications for user."""
    # Simulate system notifications
    return [
        {
            "id": "notif1",
            "type": "system_update",
            "title": "New Dashboard Features Available",
            "message": "Enhanced conversion tracking now live",
            "timestamp": datetime.now(UTC).isoformat(),
            "read": False,
        },
    ]


def _generate_funnel_suggestions(funnel_stages: list[Any]) -> list[str]:
    """Generate optimization suggestions based on funnel analysis."""
    suggestions = []

    for _i, stage in enumerate(funnel_stages[1:], 1):
        if stage.drop_off_rate > 60:
            if "checkout" in stage.stage.lower():
                suggestions.append("Simplify checkout process to reduce abandonment")
            elif "cart" in stage.stage.lower():
                suggestions.append("Add cart abandonment email sequence")
            elif "page" in stage.stage.lower():
                suggestions.append("Optimize page load speed and content")
            else:
                suggestions.append(f"Investigate high drop-off at {stage.stage} stage")

    if not suggestions:
        suggestions.append(
            "Funnel performance is healthy - consider A/B testing for optimization",
        )

    return suggestions[:3]  # Return top 3 suggestions


# Export
__all__ = ["router"]
