"""
Real-time Analytics WebSocket API
Provides live analytics streaming via WebSockets
"""

from typing import Dict, Any, Optional
from datetime import datetime
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
import json
from loguru import logger

from core.database import get_db
from core.websocket import manager
from core.auth import get_current_user_ws
from models import User, Workspace
from services.realtime_analytics_service import (
    realtime_analytics_service,
    MetricUpdate,
    MetricType,
    AggregationInterval
)


router = APIRouter()


@router.websocket("/ws/analytics/{workspace_id}")
async def analytics_websocket(
    websocket: WebSocket,
    workspace_id: str,
    db: AsyncSession = Depends(get_db)
):
    """WebSocket endpoint for real-time analytics streaming"""
    
    await manager.connect(websocket)
    user_id = None
    subscription_channel = None
    
    try:
        # Authenticate user
        user = await get_current_user_ws(websocket, db)
        if not user:
            await websocket.close(code=1008, reason="Authentication failed")
            return
            
        user_id = str(user.id)
        
        # Verify workspace access
        workspace = await db.get(Workspace, workspace_id)
        if not workspace or workspace.owner_id != user.id:
            await websocket.close(code=1008, reason="Access denied")
            return
            
        # Subscribe to real-time updates
        subscription_channel = await realtime_analytics_service.subscribe_to_updates(
            workspace_id=workspace_id,
            user_id=user_id
        )
        
        # Send initial dashboard data
        dashboard_data = await realtime_analytics_service.generate_dashboard_data(
            workspace_id=workspace_id,
            db=db
        )
        
        await websocket.send_json({
            "type": "dashboard_init",
            "data": dashboard_data
        })
        
        # Handle incoming messages
        while True:
            data = await websocket.receive_json()
            
            message_type = data.get("type")
            
            if message_type == "ping":
                # Heartbeat
                await websocket.send_json({"type": "pong"})
                
            elif message_type == "subscribe_campaign":
                # Subscribe to specific campaign updates
                campaign_id = data.get("campaign_id")
                if campaign_id:
                    campaign_channel = await realtime_analytics_service.subscribe_to_updates(
                        workspace_id=workspace_id,
                        user_id=user_id,
                        campaign_id=campaign_id
                    )
                    await websocket.send_json({
                        "type": "subscribed",
                        "channel": campaign_channel
                    })
                    
            elif message_type == "get_metrics":
                # Get specific metrics
                metric_types = [
                    MetricType(mt) for mt in data.get("metrics", [])
                    if mt in [e.value for e in MetricType]
                ]
                interval = AggregationInterval[data.get("interval", "MINUTE")]
                duration = data.get("duration", 3600)
                campaign_id = data.get("campaign_id")
                
                metrics = await realtime_analytics_service.get_real_time_metrics(
                    workspace_id=workspace_id,
                    campaign_id=campaign_id,
                    metric_types=metric_types,
                    interval=interval,
                    duration=duration
                )
                
                await websocket.send_json({
                    "type": "metrics_response",
                    "data": metrics
                })
                
            elif message_type == "set_interval":
                # Change update interval
                interval = data.get("interval", 1000)  # milliseconds
                await websocket.send_json({
                    "type": "interval_set",
                    "interval": interval
                })
                
    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected for user {user_id}")
    except Exception as e:
        logger.error(f"WebSocket error: {str(e)}")
        await websocket.close(code=1011, reason="Internal error")
    finally:
        # Clean up
        if user_id:
            await manager.disconnect(websocket)
            
        if subscription_channel and user_id:
            await realtime_analytics_service.unsubscribe_from_updates(
                subscription_channel,
                user_id
            )


@router.websocket("/ws/analytics/campaign/{campaign_id}")
async def campaign_analytics_websocket(
    websocket: WebSocket,
    campaign_id: str,
    db: AsyncSession = Depends(get_db)
):
    """WebSocket endpoint for campaign-specific analytics"""
    
    await manager.connect(websocket)
    user_id = None
    subscription_channel = None
    
    try:
        # Authenticate user
        user = await get_current_user_ws(websocket, db)
        if not user:
            await websocket.close(code=1008, reason="Authentication failed")
            return
            
        user_id = str(user.id)
        
        # Verify campaign access
        # TODO: Add campaign access check
        
        # Subscribe to campaign updates
        subscription_channel = await realtime_analytics_service.subscribe_to_updates(
            workspace_id="",  # Will be determined from campaign
            user_id=user_id,
            campaign_id=campaign_id
        )
        
        # Send initial campaign data
        campaign_metrics = await realtime_analytics_service.get_real_time_metrics(
            workspace_id="",  # Will be determined from campaign
            campaign_id=campaign_id,
            interval=AggregationInterval.MINUTE,
            duration=3600
        )
        
        await websocket.send_json({
            "type": "campaign_init",
            "data": campaign_metrics
        })
        
        # Keep connection alive
        while True:
            data = await websocket.receive_json()
            
            if data.get("type") == "ping":
                await websocket.send_json({"type": "pong"})
                
    except WebSocketDisconnect:
        logger.info(f"Campaign WebSocket disconnected for user {user_id}")
    except Exception as e:
        logger.error(f"Campaign WebSocket error: {str(e)}")
        await websocket.close(code=1011, reason="Internal error")
    finally:
        # Clean up
        if user_id:
            await manager.disconnect(websocket)
            
        if subscription_channel and user_id:
            await realtime_analytics_service.unsubscribe_from_updates(
                subscription_channel,
                user_id
            )


# API endpoints for managing real-time analytics

@router.post("/analytics/track")
async def track_metric(
    workspace_id: str,
    metric_type: str,
    value: float,
    campaign_id: Optional[str] = None,
    metadata: Optional[Dict[str, Any]] = None,
    current_user: User = Depends(get_current_user_ws),
    db: AsyncSession = Depends(get_db)
):
    """Track a metric update (for testing/simulation)"""
    
    # Verify workspace access
    workspace = await db.get(Workspace, workspace_id)
    if not workspace or workspace.owner_id != current_user.id:
        return {"error": "Access denied"}
        
    # Create metric update
    update = MetricUpdate(
        workspace_id=workspace_id,
        campaign_id=campaign_id,
        metric_type=MetricType(metric_type),
        value=value,
        timestamp=datetime.utcnow(),
        metadata=metadata
    )
    
    # Track the metric
    await realtime_analytics_service.track_metric(update)
    
    return {
        "status": "tracked",
        "metric": metric_type,
        "value": value,
        "timestamp": update.timestamp.isoformat()
    }


@router.get("/analytics/metrics/{workspace_id}")
async def get_real_time_metrics(
    workspace_id: str,
    metrics: Optional[str] = Query(None, description="Comma-separated metric types"),
    interval: str = Query("MINUTE", description="Aggregation interval"),
    duration: int = Query(3600, description="Duration in seconds"),
    campaign_id: Optional[str] = None,
    current_user: User = Depends(get_current_user_ws),
    db: AsyncSession = Depends(get_db)
):
    """Get real-time metrics via REST API"""
    
    # Verify workspace access
    workspace = await db.get(Workspace, workspace_id)
    if not workspace or workspace.owner_id != current_user.id:
        return {"error": "Access denied"}
        
    # Parse metrics
    metric_types = None
    if metrics:
        metric_types = [
            MetricType(mt.strip()) 
            for mt in metrics.split(",")
            if mt.strip() in [e.value for e in MetricType]
        ]
        
    # Get metrics
    data = await realtime_analytics_service.get_real_time_metrics(
        workspace_id=workspace_id,
        campaign_id=campaign_id,
        metric_types=metric_types,
        interval=AggregationInterval[interval],
        duration=duration
    )
    
    return data


@router.get("/analytics/dashboard/{workspace_id}")
async def get_dashboard_data(
    workspace_id: str,
    current_user: User = Depends(get_current_user_ws),
    db: AsyncSession = Depends(get_db)
):
    """Get complete dashboard data"""
    
    # Verify workspace access
    workspace = await db.get(Workspace, workspace_id)
    if not workspace or workspace.owner_id != current_user.id:
        return {"error": "Access denied"}
        
    # Generate dashboard data
    data = await realtime_analytics_service.generate_dashboard_data(
        workspace_id=workspace_id,
        db=db
    )
    
    return data