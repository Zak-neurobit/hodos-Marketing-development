"""
Monitoring and Metrics API Endpoints
Provides health checks, metrics, and system status
"""

from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, Query, HTTPException
from fastapi.responses import PlainTextResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from backend.core.database import get_async_db
from backend.core.auth import get_current_user, require_admin
from backend.core.monitoring import (
    detailed_health_check,
    metrics_endpoint,
    get_system_metrics,
    logger
)
from backend.models.user import User
from backend.models.campaign import Campaign
from backend.models.workspace import Workspace


router = APIRouter()


@router.get("/health")
async def health_check():
    """Basic health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat()
    }


@router.get("/health/detailed")
async def health_check_detailed(
    current_user: User = Depends(require_admin)
):
    """Detailed health check with component status (admin only)"""
    return await detailed_health_check()


@router.get("/metrics", response_class=PlainTextResponse)
async def prometheus_metrics(
    current_user: User = Depends(require_admin)
):
    """Prometheus metrics endpoint (admin only)"""
    return await metrics_endpoint()


@router.get("/status")
async def system_status(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db)
):
    """Get system status and statistics"""
    
    # Get user's workspaces
    user_workspaces = await db.execute(
        select(Workspace).where(Workspace.owner_id == current_user.id)
    )
    workspaces = user_workspaces.scalars().all()
    
    # Get campaign statistics
    total_campaigns = 0
    active_campaigns = 0
    
    for workspace in workspaces:
        campaigns = await db.execute(
            select(Campaign).where(Campaign.workspace_id == workspace.id)
        )
        workspace_campaigns = campaigns.scalars().all()
        
        total_campaigns += len(workspace_campaigns)
        active_campaigns += sum(1 for c in workspace_campaigns if c.status == "active")
    
    return {
        "user": {
            "id": str(current_user.id),
            "email": current_user.email,
            "workspaces": len(workspaces)
        },
        "campaigns": {
            "total": total_campaigns,
            "active": active_campaigns
        },
        "system": get_system_metrics(),
        "timestamp": datetime.utcnow().isoformat()
    }


@router.get("/logs")
async def get_logs(
    current_user: User = Depends(require_admin),
    level: Optional[str] = Query("INFO", description="Log level filter"),
    limit: int = Query(100, le=1000),
    offset: int = Query(0, ge=0)
):
    """Get application logs (admin only)"""
    
    # In production, this would query from a log aggregation service
    # For now, return a sample response
    
    return {
        "logs": [
            {
                "timestamp": datetime.utcnow().isoformat(),
                "level": level,
                "message": "Sample log entry",
                "extra": {
                    "user_id": str(current_user.id),
                    "action": "viewed_logs"
                }
            }
        ],
        "total": 1,
        "limit": limit,
        "offset": offset
    }


@router.get("/errors")
async def get_recent_errors(
    current_user: User = Depends(require_admin),
    hours: int = Query(24, le=168)  # Max 7 days
):
    """Get recent errors from the system (admin only)"""
    
    # In production, this would query from Sentry or error tracking service
    # For now, return a sample response
    
    since = datetime.utcnow() - timedelta(hours=hours)
    
    return {
        "errors": [],
        "since": since.isoformat(),
        "count": 0
    }


@router.get("/performance")
async def performance_metrics(
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_async_db)
):
    """Get performance metrics (admin only)"""
    
    # Get database performance metrics
    db_metrics = await get_database_metrics(db)
    
    # Get API performance metrics
    api_metrics = {
        "average_response_time": 0.125,  # seconds
        "requests_per_minute": 450,
        "error_rate": 0.02,  # 2%
        "cache_hit_rate": 0.85  # 85%
    }
    
    # Get AI generation metrics
    ai_metrics = {
        "average_generation_time": 2.5,  # seconds
        "tokens_per_minute": 15000,
        "cost_per_generation": 0.05  # USD
    }
    
    return {
        "database": db_metrics,
        "api": api_metrics,
        "ai": ai_metrics,
        "timestamp": datetime.utcnow().isoformat()
    }


@router.get("/alerts")
async def get_active_alerts(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db)
):
    """Get active alerts for user's workspaces"""
    
    # Get user's workspace IDs
    workspace_ids = await db.execute(
        select(Workspace.id).where(Workspace.owner_id == current_user.id)
    )
    workspace_ids = [str(w) for w in workspace_ids.scalars().all()]
    
    # In production, this would query from an alerting system
    # For now, return sample alerts
    
    alerts = []
    
    # Check for budget alerts
    campaigns = await db.execute(
        select(Campaign).where(
            Campaign.workspace_id.in_(workspace_ids),
            Campaign.status == "active"
        )
    )
    
    for campaign in campaigns.scalars().all():
        if campaign.budget and campaign.budget > 0:
            # Simulate budget alert
            spent_percentage = 0.85  # 85% spent
            if spent_percentage > 0.8:
                alerts.append({
                    "id": f"budget_{campaign.id}",
                    "type": "budget_warning",
                    "severity": "warning",
                    "title": f"Budget Alert: {campaign.name}",
                    "message": f"Campaign has used {spent_percentage*100:.0f}% of budget",
                    "campaign_id": str(campaign.id),
                    "workspace_id": str(campaign.workspace_id),
                    "created_at": datetime.utcnow().isoformat()
                })
    
    return {
        "alerts": alerts,
        "count": len(alerts)
    }


@router.post("/alerts/{alert_id}/dismiss")
async def dismiss_alert(
    alert_id: str,
    current_user: User = Depends(get_current_user)
):
    """Dismiss an alert"""
    
    # In production, this would update the alert status
    logger.info(
        "Alert dismissed",
        extra={
            "alert_id": alert_id,
            "user_id": str(current_user.id)
        }
    )
    
    return {"status": "dismissed"}


@router.get("/usage")
async def get_usage_metrics(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
    days: int = Query(30, le=90)
):
    """Get usage metrics for the last N days"""
    
    since = datetime.utcnow() - timedelta(days=days)
    
    # Get user's workspaces
    workspace_ids = await db.execute(
        select(Workspace.id).where(Workspace.owner_id == current_user.id)
    )
    workspace_ids = [str(w) for w in workspace_ids.scalars().all()]
    
    # In production, this would aggregate from usage tracking
    # For now, return sample data
    
    usage = {
        "api_calls": {
            "total": 15420,
            "by_endpoint": {
                "/api/v1/campaigns": 4500,
                "/api/v1/ai/generate": 3200,
                "/api/v1/analytics": 2800
            }
        },
        "ai_generations": {
            "total": 850,
            "by_type": {
                "ad_copy": 450,
                "images": 250,
                "headlines": 150
            }
        },
        "storage": {
            "used_gb": 12.5,
            "files": 1850
        },
        "period": {
            "start": since.isoformat(),
            "end": datetime.utcnow().isoformat(),
            "days": days
        }
    }
    
    return usage


async def get_database_metrics(db: AsyncSession) -> Dict[str, Any]:
    """Get database performance metrics"""
    
    try:
        # Get connection pool stats
        pool = db.bind.pool
        
        return {
            "connections": {
                "active": pool.size(),
                "idle": pool.checked_in(),
                "overflow": pool.overflow(),
                "total": pool.size() + pool.overflow()
            },
            "queries": {
                "slow_queries": 0,  # Would track in production
                "average_time": 0.025  # seconds
            }
        }
    except Exception as e:
        logger.error(f"Failed to get database metrics: {e}")
        return {
            "error": "Failed to retrieve metrics"
        }


@router.get("/debug/websocket")
async def websocket_debug_info(
    current_user: User = Depends(require_admin)
):
    """Get WebSocket connection information (admin only)"""
    
    from backend.core.websocket import manager
    
    return {
        "active_users": len(manager.active_connections),
        "connections_by_user": {
            user_id: len(connections)
            for user_id, connections in manager.active_connections.items()
        },
        "workspace_subscriptions": {
            workspace_id: len(users)
            for workspace_id, users in manager.workspace_connections.items()
        },
        "timestamp": datetime.utcnow().isoformat()
    }


@router.post("/test/alert")
async def send_test_alert(
    current_user: User = Depends(require_admin),
    alert_type: str = Query("test", description="Type of test alert")
):
    """Send a test alert (admin only)"""
    
    from backend.core.websocket import WebSocketService
    
    await WebSocketService.send_notification(
        user_id=str(current_user.id),
        title="Test Alert",
        message=f"This is a test {alert_type} alert",
        level="info"
    )
    
    return {"status": "sent"}


# Export router
__all__ = ['router']