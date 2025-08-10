"""
Analytics and Reporting API Endpoints V2
Enhanced analytics with real-time metrics and custom reports
"""

from typing import List, Optional, Dict, Any
from datetime import date, datetime, timedelta
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel, Field
from loguru import logger

from core.database import get_db
from models import User, Workspace, Campaign, PlatformType
from services.campaign_manager import CampaignManager, PlatformManager
from services.analytics_engine import (
    AnalyticsEngine,
    MetricType,
    TimeGranularity,
    ReportType
)
from .auth import get_current_user

router = APIRouter()

# Global instances
platform_manager = PlatformManager()
campaign_manager = CampaignManager(platform_manager)
analytics_engine = AnalyticsEngine(campaign_manager)


class MetricsRequest(BaseModel):
    """Request for real-time metrics"""
    campaigns: List[Dict[str, Any]] = Field(..., description="List of campaigns with platform and campaign_id")
    metrics: List[MetricType] = Field(..., description="Metrics to retrieve")
    date_start: Optional[date] = Field(default=None)
    date_end: Optional[date] = Field(default=None)


class ReportRequest(BaseModel):
    """Request for generating reports"""
    report_type: ReportType
    campaigns: List[Dict[str, Any]]
    date_start: date
    date_end: date
    options: Optional[Dict[str, Any]] = Field(default=None, description="Report-specific options")


class DashboardConfig(BaseModel):
    """Dashboard configuration"""
    name: str
    widgets: List[Dict[str, Any]]
    layout: Dict[str, Any]
    refresh_interval: int = Field(default=300, description="Refresh interval in seconds")


class AlertRule(BaseModel):
    """Alert rule configuration"""
    name: str
    metric: MetricType
    condition: str = Field(..., description="Condition (e.g., 'value < 2.0')")
    threshold: float
    campaigns: Optional[List[Dict[str, Any]]] = None
    notification_channels: List[str] = Field(default=["email"])


@router.post("/metrics/realtime")
async def get_real_time_metrics(
    request: MetricsRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Get real-time metrics for campaigns"""
    
    try:
        # Set default date range if not provided
        if not request.date_end:
            request.date_end = date.today()
        if not request.date_start:
            request.date_start = request.date_end - timedelta(days=7)
        
        # Verify campaign access
        campaign_ids = [c["campaign_id"] for c in request.campaigns]
        
        result = await db.execute(
            select(Campaign).where(Campaign.platform_campaign_id.in_(campaign_ids))
        )
        campaigns = result.scalars().all()
        
        if len(campaigns) != len(campaign_ids):
            raise HTTPException(status_code=404, detail="Some campaigns not found")
        
        # Get metrics
        metrics = await analytics_engine.get_real_time_metrics(
            request.campaigns,
            request.metrics,
            (request.date_start, request.date_end)
        )
        
        return metrics
        
    except Exception as e:
        logger.error(f"Error fetching real-time metrics: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/reports/generate")
async def generate_report(
    request: ReportRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Generate a comprehensive report"""
    
    try:
        # Verify campaign access
        campaign_ids = [c["campaign_id"] for c in request.campaigns]
        
        result = await db.execute(
            select(Campaign).where(Campaign.platform_campaign_id.in_(campaign_ids))
        )
        campaigns = result.scalars().all()
        
        if len(campaigns) != len(campaign_ids):
            raise HTTPException(status_code=404, detail="Some campaigns not found")
        
        # Generate report
        report = await analytics_engine.generate_report(
            request.report_type,
            request.campaigns,
            (request.date_start, request.date_end),
            request.options
        )
        
        return report
        
    except Exception as e:
        logger.error(f"Error generating report: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/reports/types")
async def list_report_types(
    current_user: User = Depends(get_current_user)
) -> List[Dict[str, str]]:
    """List available report types"""
    
    report_types = []
    for report_type in ReportType:
        report_types.append({
            "value": report_type.value,
            "name": report_type.name,
            "description": get_report_description(report_type)
        })
    
    return report_types


@router.get("/metrics/types")
async def list_metric_types(
    current_user: User = Depends(get_current_user)
) -> List[Dict[str, str]]:
    """List available metric types"""
    
    metric_types = []
    for metric in MetricType:
        metric_types.append({
            "value": metric.value,
            "name": metric.name,
            "description": get_metric_description(metric)
        })
    
    return metric_types


@router.get("/metrics/summary")
async def get_metrics_summary(
    workspace_id: UUID,
    days: int = Query(default=7, ge=1, le=90),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Get summary metrics for a workspace"""
    
    try:
        # Verify workspace access
        result = await db.execute(
            select(Workspace).where(
                Workspace.id == workspace_id,
                Workspace.owner_id == current_user.id
            )
        )
        workspace = result.scalar_one_or_none()
        
        if not workspace:
            raise HTTPException(status_code=403, detail="Access denied")
        
        # Get all campaigns for workspace
        result = await db.execute(
            select(Campaign).where(Campaign.workspace_id == workspace_id)
        )
        campaigns = result.scalars().all()
        
        if not campaigns:
            return {
                "message": "No campaigns found",
                "metrics": {}
            }
        
        # Convert to format expected by analytics engine
        campaign_data = [
            {
                "platform": campaign.platform.value,
                "campaign_id": campaign.platform_campaign_id
            }
            for campaign in campaigns
        ]
        
        # Get metrics
        date_end = date.today()
        date_start = date_end - timedelta(days=days)
        
        metrics = await analytics_engine.get_real_time_metrics(
            campaign_data,
            [
                MetricType.IMPRESSIONS,
                MetricType.CLICKS,
                MetricType.CONVERSIONS,
                MetricType.SPEND,
                MetricType.REVENUE,
                MetricType.ROAS,
                MetricType.CTR,
                MetricType.CPC,
                MetricType.CPA
            ],
            (date_start, date_end)
        )
        
        # Add summary info
        metrics["workspace_id"] = str(workspace_id)
        metrics["total_campaigns"] = len(campaigns)
        metrics["days_analyzed"] = days
        
        return metrics
        
    except Exception as e:
        logger.error(f"Error fetching metrics summary: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/dashboards/create")
async def create_dashboard(
    config: DashboardConfig,
    workspace_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Create a custom dashboard"""
    
    try:
        # Verify workspace access
        result = await db.execute(
            select(Workspace).where(
                Workspace.id == workspace_id,
                Workspace.owner_id == current_user.id
            )
        )
        workspace = result.scalar_one_or_none()
        
        if not workspace:
            raise HTTPException(status_code=403, detail="Access denied")
        
        # In a real implementation, save dashboard config to database
        dashboard_id = f"dashboard_{datetime.now().timestamp()}"
        
        return {
            "dashboard_id": dashboard_id,
            "name": config.name,
            "widgets_count": len(config.widgets),
            "refresh_interval": config.refresh_interval,
            "created_at": datetime.now().isoformat(),
            "message": "Dashboard created successfully"
        }
        
    except Exception as e:
        logger.error(f"Error creating dashboard: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/alerts/create")
async def create_alert_rule(
    rule: AlertRule,
    workspace_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Create an alert rule"""
    
    try:
        # Verify workspace access
        result = await db.execute(
            select(Workspace).where(
                Workspace.id == workspace_id,
                Workspace.owner_id == current_user.id
            )
        )
        workspace = result.scalar_one_or_none()
        
        if not workspace:
            raise HTTPException(status_code=403, detail="Access denied")
        
        # In a real implementation, save alert rule to database
        alert_id = f"alert_{datetime.now().timestamp()}"
        
        return {
            "alert_id": alert_id,
            "name": rule.name,
            "metric": rule.metric.value,
            "condition": rule.condition,
            "threshold": rule.threshold,
            "notification_channels": rule.notification_channels,
            "created_at": datetime.now().isoformat(),
            "status": "active"
        }
        
    except Exception as e:
        logger.error(f"Error creating alert rule: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/performance/score")
async def get_performance_scores(
    workspace_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Get performance scores for all campaigns"""
    
    try:
        # Verify workspace access
        result = await db.execute(
            select(Workspace).where(
                Workspace.id == workspace_id,
                Workspace.owner_id == current_user.id
            )
        )
        workspace = result.scalar_one_or_none()
        
        if not workspace:
            raise HTTPException(status_code=403, detail="Access denied")
        
        # Get all campaigns
        result = await db.execute(
            select(Campaign).where(Campaign.workspace_id == workspace_id)
        )
        campaigns = result.scalars().all()
        
        if not campaigns:
            return {
                "message": "No campaigns found",
                "scores": []
            }
        
        # Calculate scores
        scores = []
        for campaign in campaigns:
            # In a real implementation, calculate actual performance score
            score = 75 + hash(campaign.platform_campaign_id) % 25  # Mock score
            
            scores.append({
                "campaign_id": campaign.platform_campaign_id,
                "platform": campaign.platform.value,
                "name": campaign.name,
                "performance_score": score,
                "status": "healthy" if score > 70 else "warning" if score > 50 else "critical"
            })
        
        # Sort by score
        scores.sort(key=lambda x: x["performance_score"], reverse=True)
        
        return {
            "total_campaigns": len(scores),
            "average_score": sum(s["performance_score"] for s in scores) / len(scores),
            "healthy_campaigns": len([s for s in scores if s["status"] == "healthy"]),
            "warning_campaigns": len([s for s in scores if s["status"] == "warning"]),
            "critical_campaigns": len([s for s in scores if s["status"] == "critical"]),
            "campaigns": scores
        }
        
    except Exception as e:
        logger.error(f"Error calculating performance scores: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/export/csv")
async def export_data_csv(
    workspace_id: UUID,
    report_type: ReportType,
    date_start: date,
    date_end: date,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Export analytics data as CSV"""
    
    try:
        # Verify workspace access
        result = await db.execute(
            select(Workspace).where(
                Workspace.id == workspace_id,
                Workspace.owner_id == current_user.id
            )
        )
        workspace = result.scalar_one_or_none()
        
        if not workspace:
            raise HTTPException(status_code=403, detail="Access denied")
        
        # In a real implementation, generate actual CSV file
        export_url = f"https://api.hodos.ai/exports/{workspace_id}_{report_type.value}_{datetime.now().timestamp()}.csv"
        
        return {
            "export_url": export_url,
            "expires_at": (datetime.now() + timedelta(hours=24)).isoformat(),
            "file_size": "2.3 MB",
            "rows": 1543,
            "message": "Export generated successfully"
        }
        
    except Exception as e:
        logger.error(f"Error exporting data: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Helper functions
def get_report_description(report_type: ReportType) -> str:
    """Get human-readable description for report type"""
    descriptions = {
        ReportType.PERFORMANCE_SUMMARY: "Overall performance metrics and trends",
        ReportType.PLATFORM_COMPARISON: "Compare performance across advertising platforms",
        ReportType.CAMPAIGN_ANALYSIS: "Detailed analysis of individual campaigns",
        ReportType.CREATIVE_PERFORMANCE: "Performance analysis of ad creatives",
        ReportType.AUDIENCE_INSIGHTS: "Audience behavior and demographic insights",
        ReportType.BUDGET_UTILIZATION: "Budget spend analysis and pacing",
        ReportType.CONVERSION_FUNNEL: "Conversion funnel analysis and drop-off points",
        ReportType.ROI_ANALYSIS: "Return on investment and profitability analysis"
    }
    return descriptions.get(report_type, "")


def get_metric_description(metric: MetricType) -> str:
    """Get human-readable description for metric"""
    descriptions = {
        MetricType.IMPRESSIONS: "Number of times ads were shown",
        MetricType.CLICKS: "Number of clicks on ads",
        MetricType.CONVERSIONS: "Number of conversion actions",
        MetricType.SPEND: "Total advertising spend",
        MetricType.REVENUE: "Total revenue generated",
        MetricType.ROAS: "Return on ad spend (Revenue/Spend)",
        MetricType.CTR: "Click-through rate (Clicks/Impressions)",
        MetricType.CPC: "Cost per click",
        MetricType.CPM: "Cost per thousand impressions",
        MetricType.CPA: "Cost per acquisition/conversion",
        MetricType.CONVERSION_RATE: "Percentage of clicks that convert"
    }
    return descriptions.get(metric, "")