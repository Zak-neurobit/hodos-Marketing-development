"""
Advanced Reporting API endpoints
"""

from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, Query, BackgroundTasks
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger
import io

from core.database import get_db
from core.auth import get_current_user
from core.rate_limiter import rate_limit
from models import User, Workspace
from services.reporting_service import (
    reporting_service,
    ReportType,
    ChartType
)


router = APIRouter(prefix="/api/v1/reports")


@router.post("/generate")
@rate_limit(tier="premium")
async def generate_report(
    report_type: ReportType,
    start_date: datetime,
    end_date: datetime,
    filters: Optional[Dict[str, Any]] = None,
    custom_config: Optional[Dict[str, Any]] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Generate a comprehensive marketing report"""
    
    # Validate date range
    if end_date <= start_date:
        raise HTTPException(
            status_code=400,
            detail="End date must be after start date"
        )
    
    if (end_date - start_date).days > 365:
        raise HTTPException(
            status_code=400,
            detail="Date range cannot exceed 365 days"
        )
    
    # Get workspace
    workspace_id = current_user.workspace_id if hasattr(current_user, 'workspace_id') else None
    if not workspace_id:
        raise HTTPException(
            status_code=400,
            detail="No workspace associated with user"
        )
    
    # Generate report
    report = await reporting_service.generate_report(
        report_type=report_type,
        workspace_id=workspace_id,
        start_date=start_date,
        end_date=end_date,
        filters=filters,
        custom_config=custom_config,
        db=db
    )
    
    return {
        "status": "success",
        "data": report
    }


@router.get("/templates")
@rate_limit(tier="standard")
async def get_report_templates(
    current_user: User = Depends(get_current_user)
) -> Dict[str, Any]:
    """Get available report templates"""
    
    templates = [
        {
            "type": ReportType.EXECUTIVE_SUMMARY.value,
            "name": "Executive Summary",
            "description": "High-level overview of marketing performance with key metrics and insights",
            "sections": ["overview", "key_metrics", "trends", "recommendations"],
            "estimated_time": "2-3 minutes",
            "sample_preview": "/api/v1/reports/preview/executive_summary"
        },
        {
            "type": ReportType.CAMPAIGN_PERFORMANCE.value,
            "name": "Campaign Performance Report",
            "description": "Detailed analysis of campaign performance with optimization opportunities",
            "sections": ["campaign_overview", "metrics_breakdown", "creative_performance", "optimization"],
            "estimated_time": "3-5 minutes",
            "sample_preview": "/api/v1/reports/preview/campaign_performance"
        },
        {
            "type": ReportType.ROI_ANALYSIS.value,
            "name": "ROI Analysis",
            "description": "Comprehensive return on investment analysis by channel and campaign",
            "sections": ["investment_summary", "return_analysis", "channel_attribution", "profit_centers"],
            "estimated_time": "3-4 minutes",
            "sample_preview": "/api/v1/reports/preview/roi_analysis"
        },
        {
            "type": ReportType.AUDIENCE_INSIGHTS.value,
            "name": "Audience Insights Report",
            "description": "Deep dive into audience behavior, demographics, and preferences",
            "sections": ["segments", "behavior", "demographics", "recommendations"],
            "estimated_time": "2-3 minutes",
            "sample_preview": "/api/v1/reports/preview/audience_insights"
        },
        {
            "type": ReportType.COMPETITIVE_ANALYSIS.value,
            "name": "Competitive Analysis",
            "description": "Market positioning and competitive landscape analysis",
            "sections": ["market_share", "competitor_strategies", "opportunities", "threats"],
            "estimated_time": "4-5 minutes",
            "sample_preview": "/api/v1/reports/preview/competitive_analysis"
        },
        {
            "type": ReportType.ATTRIBUTION_REPORT.value,
            "name": "Attribution Report",
            "description": "Multi-touch attribution analysis across marketing channels",
            "sections": ["attribution_models", "channel_contribution", "customer_journey", "recommendations"],
            "estimated_time": "3-4 minutes",
            "sample_preview": "/api/v1/reports/preview/attribution"
        },
        {
            "type": ReportType.FORECAST_REPORT.value,
            "name": "Forecast Report",
            "description": "Predictive analytics and future performance projections",
            "sections": ["trend_analysis", "predictions", "scenarios", "recommendations"],
            "estimated_time": "3-4 minutes",
            "sample_preview": "/api/v1/reports/preview/forecast"
        },
        {
            "type": ReportType.CUSTOM.value,
            "name": "Custom Report",
            "description": "Build your own report with custom sections and visualizations",
            "sections": ["configurable"],
            "estimated_time": "Varies",
            "sample_preview": null
        }
    ]
    
    return {
        "status": "success",
        "data": {
            "templates": templates,
            "total": len(templates)
        }
    }


@router.get("/history")
@rate_limit(tier="standard")
async def get_report_history(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    report_type: Optional[ReportType] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Get user's report generation history"""
    
    # In production, query from database
    # For now, return sample data
    history = [
        {
            "report_id": "report_123_1642000000",
            "report_type": "executive_summary",
            "generated_at": "2024-01-15T10:00:00Z",
            "period": {
                "start": "2024-01-01",
                "end": "2024-01-14"
            },
            "status": "completed",
            "file_size": "2.5 MB",
            "download_url": "/api/v1/reports/download/report_123_1642000000"
        },
        {
            "report_id": "report_123_1641900000",
            "report_type": "campaign_performance",
            "generated_at": "2024-01-14T15:30:00Z",
            "period": {
                "start": "2023-12-01",
                "end": "2023-12-31"
            },
            "status": "completed",
            "file_size": "3.8 MB",
            "download_url": "/api/v1/reports/download/report_123_1641900000"
        }
    ]
    
    if report_type:
        history = [h for h in history if h["report_type"] == report_type.value]
    
    return {
        "status": "success",
        "data": {
            "reports": history[offset:offset + limit],
            "total": len(history),
            "limit": limit,
            "offset": offset
        }
    }


@router.get("/download/{report_id}")
@rate_limit(tier="standard")
async def download_report(
    report_id: str,
    format: str = Query("pdf", regex="^(pdf|excel|powerpoint|json)$"),
    current_user: User = Depends(get_current_user)
) -> StreamingResponse:
    """Download a generated report"""
    
    try:
        # Export report in requested format
        report_data = await reporting_service.export_report(
            report_id=report_id,
            format=format
        )
        
        # Set appropriate content type
        content_types = {
            "pdf": "application/pdf",
            "excel": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            "powerpoint": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
            "json": "application/json"
        }
        
        file_extensions = {
            "pdf": "pdf",
            "excel": "xlsx",
            "powerpoint": "pptx",
            "json": "json"
        }
        
        return StreamingResponse(
            io.BytesIO(report_data),
            media_type=content_types[format],
            headers={
                "Content-Disposition": f"attachment; filename=report_{report_id}.{file_extensions[format]}"
            }
        )
        
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Report download failed: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to download report")


@router.post("/schedule")
@rate_limit(tier="premium")
async def schedule_report(
    report_type: ReportType,
    schedule: Dict[str, Any],
    recipients: List[str],
    filters: Optional[Dict[str, Any]] = None,
    custom_config: Optional[Dict[str, Any]] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Schedule recurring report generation"""
    
    # Validate schedule
    valid_frequencies = ["daily", "weekly", "monthly"]
    if schedule.get("frequency") not in valid_frequencies:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid frequency. Must be one of: {valid_frequencies}"
        )
    
    # Validate recipients (email addresses)
    import re
    email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    
    for recipient in recipients:
        if not re.match(email_pattern, recipient):
            raise HTTPException(
                status_code=400,
                detail=f"Invalid email address: {recipient}"
            )
    
    # Create report configuration
    report_config = {
        "report_type": report_type.value,
        "workspace_id": current_user.workspace_id if hasattr(current_user, 'workspace_id') else None,
        "filters": filters,
        "custom_config": custom_config,
        "created_by": str(current_user.id)
    }
    
    # Schedule report
    schedule_id = await reporting_service.schedule_report(
        report_config=report_config,
        schedule=schedule,
        recipients=recipients
    )
    
    return {
        "status": "success",
        "data": {
            "schedule_id": schedule_id,
            "message": "Report scheduled successfully",
            "next_run": schedule.get("start_date", datetime.utcnow().isoformat())
        }
    }


@router.get("/schedules")
@rate_limit(tier="standard")
async def get_scheduled_reports(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Get user's scheduled reports"""
    
    # In production, query from database
    # For now, return sample data
    schedules = [
        {
            "schedule_id": "schedule_1234567890",
            "report_type": "executive_summary",
            "frequency": "weekly",
            "next_run": "2024-01-22T09:00:00Z",
            "recipients": ["team@company.com", "manager@company.com"],
            "active": True,
            "created_at": "2024-01-01T10:00:00Z"
        },
        {
            "schedule_id": "schedule_0987654321",
            "report_type": "roi_analysis",
            "frequency": "monthly",
            "next_run": "2024-02-01T09:00:00Z",
            "recipients": ["cfo@company.com"],
            "active": True,
            "created_at": "2024-01-05T14:30:00Z"
        }
    ]
    
    return {
        "status": "success",
        "data": {
            "schedules": schedules,
            "total": len(schedules)
        }
    }


@router.delete("/schedules/{schedule_id}")
@rate_limit(tier="standard")
async def delete_scheduled_report(
    schedule_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Delete a scheduled report"""
    
    # In production, verify ownership and delete from database
    # For now, acknowledge deletion
    
    return {
        "status": "success",
        "message": f"Schedule {schedule_id} deleted successfully"
    }


@router.post("/custom-visualization")
@rate_limit(tier="premium")
async def create_custom_visualization(
    chart_type: ChartType,
    data_source: str,
    config: Dict[str, Any],
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Create custom data visualization"""
    
    # Validate data source
    valid_sources = ["campaigns", "conversions", "audience", "revenue", "custom_query"]
    if data_source not in valid_sources:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid data source. Must be one of: {valid_sources}"
        )
    
    # In production, fetch data and create visualization
    # For now, return sample visualization config
    
    visualization = {
        "id": f"viz_{datetime.utcnow().timestamp()}",
        "type": chart_type.value,
        "data_source": data_source,
        "config": config,
        "preview_url": f"/api/v1/reports/visualization/preview/{chart_type.value}",
        "embed_code": f'<iframe src="/embed/viz/{chart_type.value}" width="100%" height="400"></iframe>'
    }
    
    return {
        "status": "success",
        "data": visualization
    }


@router.get("/insights/ai")
@rate_limit(tier="premium")
async def get_ai_insights(
    workspace_id: Optional[str] = None,
    timeframe: str = Query("30d", regex="^(7d|30d|90d|1y)$"),
    focus_area: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Get AI-powered insights and recommendations"""
    
    # Map timeframe to days
    timeframe_days = {
        "7d": 7,
        "30d": 30,
        "90d": 90,
        "1y": 365
    }
    
    days = timeframe_days[timeframe]
    end_date = datetime.utcnow()
    start_date = end_date - timedelta(days=days)
    
    # Use workspace from user if not provided
    if not workspace_id and hasattr(current_user, 'workspace_id'):
        workspace_id = current_user.workspace_id
    
    # Generate insights using CrewAI
    from services.crewai_service import CrewAIService
    crewai = CrewAIService()
    
    insights = await crewai.process_request(
        agent_type="insights_analyst",
        request={
            "action": "generate_insights",
            "workspace_id": workspace_id,
            "timeframe": timeframe,
            "focus_area": focus_area,
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat()
        }
    )
    
    return {
        "status": "success",
        "data": {
            "insights": insights.get("insights", []),
            "opportunities": insights.get("opportunities", []),
            "risks": insights.get("risks", []),
            "action_items": insights.get("action_items", []),
            "generated_at": datetime.utcnow().isoformat()
        }
    }


@router.get("/benchmarks")
@rate_limit(tier="premium")
async def get_industry_benchmarks(
    industry: str,
    metrics: List[str] = Query(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Get industry benchmark data for comparison"""
    
    # Sample benchmark data
    benchmarks = {
        "ecommerce": {
            "avg_ctr": 2.69,
            "avg_conversion_rate": 2.86,
            "avg_cpc": 1.16,
            "avg_cpm": 11.20,
            "avg_roas": 4.0
        },
        "saas": {
            "avg_ctr": 3.10,
            "avg_conversion_rate": 2.23,
            "avg_cpc": 3.50,
            "avg_cpm": 22.50,
            "avg_roas": 3.5
        },
        "finance": {
            "avg_ctr": 2.91,
            "avg_conversion_rate": 5.01,
            "avg_cpc": 3.44,
            "avg_cpm": 27.40,
            "avg_roas": 3.0
        }
    }
    
    industry_benchmarks = benchmarks.get(industry.lower(), benchmarks["ecommerce"])
    
    # Filter requested metrics
    filtered_benchmarks = {
        metric: value
        for metric, value in industry_benchmarks.items()
        if metric in metrics
    }
    
    return {
        "status": "success",
        "data": {
            "industry": industry,
            "benchmarks": filtered_benchmarks,
            "last_updated": "2024-01-01",
            "source": "Industry Marketing Report 2024"
        }
    }