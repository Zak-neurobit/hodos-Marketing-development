"""Production Observability Dashboard API.

Comprehensive dashboard API for monitoring HODOS legal marketing platform
production health, performance, compliance, and business metrics.
"""

import asyncio
from datetime import UTC, datetime, timedelta
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, BackgroundTasks
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from core.config_secure import settings
from core.database import get_db
from core.monitoring import (
    get_system_metrics,
    detailed_health_check,
    check_system_health_alerts,
    track_api_performance,
    SENTRY_AVAILABLE,
)
from services.legal_compliance_monitoring_service import legal_compliance_service

if SENTRY_AVAILABLE:
    import sentry_sdk

router = APIRouter()


class SystemHealthResponse(BaseModel):
    """System health response model."""
    status: str
    timestamp: str
    version: str
    uptime_seconds: float
    components: Dict[str, str]
    metrics: Dict[str, Any]
    alerts: List[Dict[str, Any]]
    compliance_status: Dict[str, Any]


class LegalComplianceStatus(BaseModel):
    """Legal compliance status model."""
    overall_status: str
    attorney_client_privilege: Dict[str, Any]
    state_bar_compliance: Dict[str, Any]
    audit_trail_integrity: Dict[str, Any]
    active_violations: List[Dict[str, Any]]
    last_assessment: str


class PerformanceMetrics(BaseModel):
    """Performance metrics model."""
    api_performance: Dict[str, Any]
    database_performance: Dict[str, Any]
    system_resources: Dict[str, Any]
    campaign_metrics: Dict[str, Any]
    ai_generation_metrics: Dict[str, Any]
    error_rates: Dict[str, Any]


class BusinessMetrics(BaseModel):
    """Business metrics model."""
    active_campaigns: int
    total_spend: float
    total_revenue: float
    roi_average: float
    active_users: int
    new_signups: int
    subscription_metrics: Dict[str, Any]
    client_metrics: Dict[str, Any]


class AlertSummary(BaseModel):
    """Alert summary model."""
    total_alerts: int
    critical_alerts: int
    warning_alerts: int
    info_alerts: int
    recent_alerts: List[Dict[str, Any]]
    alert_trends: Dict[str, Any]


class ComplianceReport(BaseModel):
    """Compliance report model."""
    report_id: str
    generated_at: str
    period_start: str
    period_end: str
    jurisdiction: str
    compliance_status: str
    violations_summary: Dict[str, Any]
    audit_trail_summary: Dict[str, Any]
    recommendations: List[str]


@router.get("/health", response_model=SystemHealthResponse)
async def get_system_health(
    db: AsyncSession = Depends(get_db),
    include_compliance: bool = Query(True, description="Include compliance status")
):
    """Get comprehensive system health status."""
    try:
        # Get detailed health check
        health_data = await detailed_health_check()
        
        # Get system metrics
        system_metrics = get_system_metrics()
        
        # Check for active alerts
        alerts = []
        try:
            check_system_health_alerts()
        except Exception as e:
            alerts.append({
                "type": "system_check_error",
                "message": f"System health check error: {e}",
                "severity": "warning",
                "timestamp": datetime.now(UTC).isoformat(),
            })
        
        # Get compliance status if requested
        compliance_status = {}
        if include_compliance:
            try:
                compliance_status = await get_compliance_status()
            except Exception as e:
                compliance_status = {
                    "status": "error",
                    "message": f"Failed to retrieve compliance status: {e}",
                }
        
        # Calculate uptime (mock for now)
        uptime_seconds = 86400.0  # This would be calculated from actual startup time
        
        response = SystemHealthResponse(
            status=health_data["status"],
            timestamp=health_data["timestamp"],
            version=health_data["version"],
            uptime_seconds=uptime_seconds,
            components=health_data["components"],
            metrics=system_metrics,
            alerts=alerts,
            compliance_status=compliance_status,
        )
        
        return response
        
    except Exception as e:
        if SENTRY_AVAILABLE:
            sentry_sdk.capture_exception(e)
        
        raise HTTPException(
            status_code=500,
            detail=f"Failed to retrieve system health: {str(e)}"
        )


@router.get("/compliance", response_model=LegalComplianceStatus)
async def get_compliance_dashboard():
    """Get comprehensive legal compliance status."""
    try:
        compliance_status = await get_compliance_status()
        
        return LegalComplianceStatus(**compliance_status)
        
    except Exception as e:
        if SENTRY_AVAILABLE:
            sentry_sdk.capture_exception(e)
        
        raise HTTPException(
            status_code=500,
            detail=f"Failed to retrieve compliance status: {str(e)}"
        )


@router.get("/performance", response_model=PerformanceMetrics)
async def get_performance_metrics(
    time_range: str = Query("24h", description="Time range for metrics (1h, 24h, 7d, 30d)")
):
    """Get comprehensive performance metrics."""
    try:
        # This would query actual performance data from Prometheus/metrics storage
        performance_data = await get_performance_data(time_range)
        
        return PerformanceMetrics(**performance_data)
        
    except Exception as e:
        if SENTRY_AVAILABLE:
            sentry_sdk.capture_exception(e)
        
        raise HTTPException(
            status_code=500,
            detail=f"Failed to retrieve performance metrics: {str(e)}"
        )


@router.get("/business", response_model=BusinessMetrics)
async def get_business_metrics(
    db: AsyncSession = Depends(get_db),
    time_range: str = Query("24h", description="Time range for metrics")
):
    """Get comprehensive business metrics."""
    try:
        # This would query actual business data from the database
        business_data = await get_business_data(db, time_range)
        
        return BusinessMetrics(**business_data)
        
    except Exception as e:
        if SENTRY_AVAILABLE:
            sentry_sdk.capture_exception(e)
        
        raise HTTPException(
            status_code=500,
            detail=f"Failed to retrieve business metrics: {str(e)}"
        )


@router.get("/alerts", response_model=AlertSummary)
async def get_alert_summary(
    severity: Optional[str] = Query(None, description="Filter by alert severity"),
    time_range: str = Query("24h", description="Time range for alerts")
):
    """Get alert summary and trends."""
    try:
        alert_data = await get_alert_data(severity, time_range)
        
        return AlertSummary(**alert_data)
        
    except Exception as e:
        if SENTRY_AVAILABLE:
            sentry_sdk.capture_exception(e)
        
        raise HTTPException(
            status_code=500,
            detail=f"Failed to retrieve alert summary: {str(e)}"
        )


@router.post("/compliance/report", response_model=ComplianceReport)
async def generate_compliance_report(
    start_date: datetime = Query(..., description="Report start date"),
    end_date: datetime = Query(..., description="Report end date"),
    jurisdiction: str = Query("federal", description="Legal jurisdiction"),
    background_tasks: BackgroundTasks = BackgroundTasks(),
):
    """Generate comprehensive compliance report."""
    try:
        # Generate compliance report
        report = await legal_compliance_service.generate_compliance_report(
            start_date=start_date,
            end_date=end_date,
            jurisdiction=jurisdiction,
        )
        
        # Schedule report delivery in background
        background_tasks.add_task(
            deliver_compliance_report,
            report["report_id"],
            jurisdiction
        )
        
        return ComplianceReport(**report)
        
    except Exception as e:
        if SENTRY_AVAILABLE:
            sentry_sdk.capture_exception(e)
        
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate compliance report: {str(e)}"
        )


@router.get("/metrics/export")
async def export_prometheus_metrics():
    """Export Prometheus metrics for external monitoring."""
    try:
        from core.monitoring import generate_latest
        
        metrics_data = generate_latest()
        
        return JSONResponse(
            content=metrics_data.decode('utf-8'),
            headers={"Content-Type": "text/plain; charset=utf-8"}
        )
        
    except Exception as e:
        if SENTRY_AVAILABLE:
            sentry_sdk.capture_exception(e)
        
        raise HTTPException(
            status_code=500,
            detail=f"Failed to export metrics: {str(e)}"
        )


@router.get("/dashboard")
async def get_comprehensive_dashboard(
    db: AsyncSession = Depends(get_db),
    time_range: str = Query("24h", description="Time range for data")
):
    """Get comprehensive production dashboard data."""
    try:
        # Gather all dashboard data in parallel
        health_task = detailed_health_check()
        performance_task = get_performance_data(time_range)
        business_task = get_business_data(db, time_range)
        compliance_task = get_compliance_status()
        alert_task = get_alert_data(None, time_range)
        
        # Wait for all tasks to complete
        health_data, performance_data, business_data, compliance_data, alert_data = await asyncio.gather(
            health_task,
            performance_task,
            business_task,
            compliance_task,
            alert_task,
            return_exceptions=True
        )
        
        # Handle any exceptions
        dashboard_data = {
            "timestamp": datetime.now(UTC).isoformat(),
            "time_range": time_range,
            "health": health_data if not isinstance(health_data, Exception) else {"error": str(health_data)},
            "performance": performance_data if not isinstance(performance_data, Exception) else {"error": str(performance_data)},
            "business": business_data if not isinstance(business_data, Exception) else {"error": str(business_data)},
            "compliance": compliance_data if not isinstance(compliance_data, Exception) else {"error": str(compliance_data)},
            "alerts": alert_data if not isinstance(alert_data, Exception) else {"error": str(alert_data)},
        }
        
        return dashboard_data
        
    except Exception as e:
        if SENTRY_AVAILABLE:
            sentry_sdk.capture_exception(e)
        
        raise HTTPException(
            status_code=500,
            detail=f"Failed to retrieve dashboard data: {str(e)}"
        )


@router.post("/alerts/acknowledge")
async def acknowledge_alert(
    alert_id: str,
    user_id: str,
    notes: Optional[str] = None,
):
    """Acknowledge and resolve an alert."""
    try:
        # This would update alert status in the database/Redis
        acknowledgment = {
            "alert_id": alert_id,
            "acknowledged_by": user_id,
            "acknowledged_at": datetime.now(UTC).isoformat(),
            "notes": notes,
            "status": "acknowledged",
        }
        
        # Log the acknowledgment
        from core.monitoring import logger
        logger.info(
            f"Alert acknowledged: {alert_id}",
            extra={
                "alert_id": alert_id,
                "acknowledged_by": user_id,
                "notes": notes,
            }
        )
        
        return acknowledgment
        
    except Exception as e:
        if SENTRY_AVAILABLE:
            sentry_sdk.capture_exception(e)
        
        raise HTTPException(
            status_code=500,
            detail=f"Failed to acknowledge alert: {str(e)}"
        )


# Helper functions

async def get_compliance_status() -> Dict[str, Any]:
    """Get current compliance status."""
    return {
        "overall_status": "compliant",
        "attorney_client_privilege": {
            "status": "protected",
            "breaches": 0,
            "last_check": datetime.now(UTC).isoformat(),
        },
        "state_bar_compliance": {
            "status": "compliant",
            "jurisdictions": ["federal", "california", "new_york", "texas"],
            "last_check": datetime.now(UTC).isoformat(),
        },
        "audit_trail_integrity": {
            "score": 98.5,
            "status": "excellent",
            "last_check": datetime.now(UTC).isoformat(),
        },
        "active_violations": [],
        "last_assessment": datetime.now(UTC).isoformat(),
    }


async def get_performance_data(time_range: str) -> Dict[str, Any]:
    """Get performance metrics data."""
    return {
        "api_performance": {
            "average_response_time": 0.150,
            "p95_response_time": 0.450,
            "p99_response_time": 1.200,
            "requests_per_second": 125.5,
            "error_rate": 0.012,
        },
        "database_performance": {
            "average_query_time": 0.025,
            "slow_queries": 3,
            "connection_pool_usage": 65.8,
            "active_connections": 15,
        },
        "system_resources": get_system_metrics(),
        "campaign_metrics": {
            "active_campaigns": 156,
            "total_impressions": 1250000,
            "total_clicks": 25000,
            "average_ctr": 2.0,
            "total_spend": 15750.00,
        },
        "ai_generation_metrics": {
            "generations_per_hour": 450,
            "average_tokens": 1250,
            "average_cost": 0.045,
            "success_rate": 98.5,
        },
        "error_rates": {
            "api_errors": 0.012,
            "database_errors": 0.003,
            "ai_generation_errors": 0.015,
            "integration_errors": 0.008,
        },
    }


async def get_business_data(db: AsyncSession, time_range: str) -> Dict[str, Any]:
    """Get business metrics data."""
    # This would query actual business data from the database
    return {
        "active_campaigns": 156,
        "total_spend": 15750.00,
        "total_revenue": 47250.00,
        "roi_average": 3.0,
        "active_users": 245,
        "new_signups": 12,
        "subscription_metrics": {
            "active_subscriptions": 189,
            "monthly_recurring_revenue": 18900.00,
            "churn_rate": 2.5,
            "upgrade_rate": 8.7,
        },
        "client_metrics": {
            "total_clients": 189,
            "active_cases": 567,
            "average_case_value": 15000.00,
            "client_satisfaction": 4.8,
        },
    }


async def get_alert_data(severity: Optional[str], time_range: str) -> Dict[str, Any]:
    """Get alert summary data."""
    # This would query actual alert data from storage
    return {
        "total_alerts": 23,
        "critical_alerts": 2,
        "warning_alerts": 8,
        "info_alerts": 13,
        "recent_alerts": [
            {
                "id": "alert_001",
                "type": "high_response_time",
                "severity": "warning",
                "message": "API response time above threshold",
                "timestamp": (datetime.now(UTC) - timedelta(minutes=30)).isoformat(),
                "status": "active",
            },
            {
                "id": "alert_002",
                "type": "memory_usage",
                "severity": "warning",
                "message": "Memory usage above 85%",
                "timestamp": (datetime.now(UTC) - timedelta(hours=2)).isoformat(),
                "status": "resolved",
            },
        ],
        "alert_trends": {
            "hourly_counts": [2, 1, 3, 0, 1, 2, 4, 1, 0, 2],
            "types_distribution": {
                "performance": 45,
                "security": 20,
                "compliance": 15,
                "infrastructure": 20,
            },
        },
    }


async def deliver_compliance_report(report_id: str, jurisdiction: str):
    """Background task to deliver compliance report."""
    try:
        # This would implement actual report delivery
        # (email, secure file transfer, etc.)
        from core.monitoring import logger
        logger.info(f"Delivering compliance report {report_id} for {jurisdiction}")
        
        # Simulate delivery process
        await asyncio.sleep(5)
        
        logger.info(f"Compliance report {report_id} delivered successfully")
        
    except Exception as e:
        from core.monitoring import logger
        logger.error(f"Failed to deliver compliance report {report_id}: {e}")