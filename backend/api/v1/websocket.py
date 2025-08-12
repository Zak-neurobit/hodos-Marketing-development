"""
WebSocket API Endpoints
Real-time communication for campaigns, agents, and notifications
"""

from typing import Optional, Dict, Any
import json
import asyncio
from datetime import datetime

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.websocket import manager, WebSocketAuth, MessageType, WebSocketService
from backend.core.database import get_async_db
from backend.core.logging import logger
from backend.models.user import User
from backend.models.workspace import WorkspaceMember


router = APIRouter()

# Initialize WebSocket auth
websocket_auth = WebSocketAuth()


@router.websocket("/ws")
async def websocket_endpoint(
    websocket: WebSocket,
    token: Optional[str] = Query(None),
    workspace_id: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_async_db)
):
    """
    Main WebSocket endpoint for real-time updates
    
    Query Parameters:
    - token: JWT authentication token
    - workspace_id: Optional workspace to subscribe to
    
    Message Types:
    - campaign_metrics: Real-time campaign performance data
    - agent_status: AI agent activity updates
    - notifications: User notifications
    - analytics_update: Live analytics data
    """
    
    # Authenticate user
    user = await websocket_auth(websocket, db)
    if not user:
        return
    
    # Verify workspace access if provided
    if workspace_id:
        member = await db.query(WorkspaceMember).filter(
            WorkspaceMember.workspace_id == workspace_id,
            WorkspaceMember.user_id == user.id
        ).first()
        
        if not member:
            await websocket.close(code=1008, reason="Workspace access denied")
            return
    
    # Connect user
    await manager.connect(websocket, str(user.id), workspace_id)
    
    try:
        # Send initial data
        await send_initial_data(websocket, user, workspace_id, db)
        
        # Keep connection alive and handle incoming messages
        while True:
            # Receive message from client
            data = await websocket.receive_json()
            
            # Handle different message types
            await handle_client_message(websocket, user, data, db)
            
    except WebSocketDisconnect:
        manager.disconnect(websocket, str(user.id))
        logger.info(f"User {user.id} disconnected from WebSocket")
    except Exception as e:
        logger.error(f"WebSocket error for user {user.id}: {e}")
        manager.disconnect(websocket, str(user.id))


async def send_initial_data(
    websocket: WebSocket,
    user: User,
    workspace_id: Optional[str],
    db: AsyncSession
):
    """Send initial data when client connects"""
    
    # Send user info
    await manager.send_personal_message(
        {
            "type": "user_info",
            "user": {
                "id": str(user.id),
                "email": user.email,
                "full_name": user.full_name,
                "avatar_url": user.avatar_url
            }
        },
        websocket
    )
    
    # If workspace specified, send workspace data
    if workspace_id:
        # Get active campaigns count
        from backend.models.campaign import Campaign
        active_campaigns = await db.query(Campaign).filter(
            Campaign.workspace_id == workspace_id,
            Campaign.status == "active"
        ).count()
        
        # Send workspace stats
        await manager.send_personal_message(
            {
                "type": "workspace_stats",
                "workspace_id": workspace_id,
                "stats": {
                    "active_campaigns": active_campaigns,
                    "total_spend_today": 0,  # Would calculate from metrics
                    "total_conversions_today": 0,
                    "active_agents": 0
                }
            },
            websocket
        )


async def handle_client_message(
    websocket: WebSocket,
    user: User,
    data: Dict[str, Any],
    db: AsyncSession
):
    """Handle messages from client"""
    
    message_type = data.get("type")
    
    if message_type == "ping":
        # Respond to ping
        await manager.send_personal_message(
            {
                "type": "pong",
                "timestamp": datetime.utcnow().isoformat()
            },
            websocket
        )
    
    elif message_type == "subscribe":
        # Subscribe to specific updates
        channel = data.get("channel")
        entity_id = data.get("entity_id")
        
        if channel == "campaign" and entity_id:
            # Verify campaign access
            await subscribe_to_campaign(websocket, user, entity_id, db)
        
        elif channel == "agent" and entity_id:
            # Subscribe to agent updates
            await subscribe_to_agent(websocket, user, entity_id, db)
    
    elif message_type == "unsubscribe":
        # Unsubscribe from updates
        channel = data.get("channel")
        entity_id = data.get("entity_id")
        
        # Handle unsubscribe logic
        await manager.send_personal_message(
            {
                "type": "unsubscribed",
                "channel": channel,
                "entity_id": entity_id
            },
            websocket
        )
    
    elif message_type == "get_metrics":
        # Request specific metrics
        campaign_id = data.get("campaign_id")
        metric_type = data.get("metric_type")
        
        if campaign_id:
            await send_campaign_metrics(websocket, user, campaign_id, metric_type, db)
    
    elif message_type == "agent_command":
        # Send command to AI agent
        agent_id = data.get("agent_id")
        command = data.get("command")
        params = data.get("params", {})
        
        await handle_agent_command(websocket, user, agent_id, command, params, db)


async def subscribe_to_campaign(
    websocket: WebSocket,
    user: User,
    campaign_id: str,
    db: AsyncSession
):
    """Subscribe to campaign updates"""
    from backend.models.campaign import Campaign
    
    # Verify campaign access
    campaign = await db.get(Campaign, campaign_id)
    if not campaign:
        await manager.send_personal_message(
            {
                "type": "error",
                "message": "Campaign not found"
            },
            websocket
        )
        return
    
    # Check workspace membership
    member = await db.query(WorkspaceMember).filter(
        WorkspaceMember.workspace_id == campaign.workspace_id,
        WorkspaceMember.user_id == user.id
    ).first()
    
    if not member:
        await manager.send_personal_message(
            {
                "type": "error",
                "message": "Access denied"
            },
            websocket
        )
        return
    
    # Send confirmation
    await manager.send_personal_message(
        {
            "type": "subscribed",
            "channel": "campaign",
            "entity_id": campaign_id,
            "campaign": {
                "id": str(campaign.id),
                "name": campaign.name,
                "status": campaign.status,
                "platform": campaign.platform
            }
        },
        websocket
    )
    
    # Send initial metrics
    await send_campaign_metrics(websocket, user, campaign_id, "overview", db)


async def subscribe_to_agent(
    websocket: WebSocket,
    user: User,
    agent_id: str,
    db: AsyncSession
):
    """Subscribe to AI agent updates"""
    await manager.send_personal_message(
        {
            "type": "subscribed",
            "channel": "agent",
            "entity_id": agent_id,
            "agent": {
                "id": agent_id,
                "status": "active"
            }
        },
        websocket
    )


async def send_campaign_metrics(
    websocket: WebSocket,
    user: User,
    campaign_id: str,
    metric_type: str,
    db: AsyncSession
):
    """Send campaign metrics to client"""
    # This would fetch real metrics from database
    # For now, send sample data
    
    metrics = {
        "impressions": 125000,
        "clicks": 3750,
        "conversions": 89,
        "spend": 1250.50,
        "ctr": 3.0,
        "cvr": 2.37,
        "cpc": 0.33,
        "cpa": 14.05
    }
    
    await manager.send_personal_message(
        {
            "type": MessageType.CAMPAIGN_METRICS,
            "campaign_id": campaign_id,
            "metric_type": metric_type,
            "metrics": metrics,
            "timestamp": datetime.utcnow().isoformat()
        },
        websocket
    )


async def handle_agent_command(
    websocket: WebSocket,
    user: User,
    agent_id: str,
    command: str,
    params: Dict[str, Any],
    db: AsyncSession
):
    """Handle commands sent to AI agents"""
    
    # Validate command
    valid_commands = ["start", "stop", "pause", "resume", "configure"]
    if command not in valid_commands:
        await manager.send_personal_message(
            {
                "type": "error",
                "message": f"Invalid command: {command}"
            },
            websocket
        )
        return
    
    # Send command acknowledgment
    await manager.send_personal_message(
        {
            "type": "agent_command_ack",
            "agent_id": agent_id,
            "command": command,
            "status": "processing"
        },
        websocket
    )
    
    # In production, this would trigger actual agent commands
    # For now, simulate success after a delay
    await asyncio.sleep(1)
    
    await manager.send_personal_message(
        {
            "type": MessageType.AGENT_STATUS,
            "agent_id": agent_id,
            "status": command + "_complete",
            "details": {
                "command": command,
                "params": params,
                "result": "success"
            }
        },
        websocket
    )


# WebSocket notification endpoints for internal use

@router.post("/ws/notify/user/{user_id}")
async def notify_user(
    user_id: str,
    notification: Dict[str, Any]
):
    """Send notification to specific user (internal use)"""
    await WebSocketService.send_notification(
        user_id=user_id,
        title=notification.get("title", "Notification"),
        message=notification.get("message", ""),
        level=notification.get("level", "info"),
        action=notification.get("action")
    )
    return {"status": "sent"}


@router.post("/ws/notify/workspace/{workspace_id}")
async def notify_workspace(
    workspace_id: str,
    message: Dict[str, Any]
):
    """Send message to all users in workspace (internal use)"""
    await manager.send_workspace_message(message, workspace_id)
    return {"status": "sent"}


@router.post("/ws/broadcast")
async def broadcast_message(
    message: Dict[str, Any]
):
    """Broadcast message to all connected users (internal use)"""
    await manager.broadcast(message)
    return {"status": "broadcast"}


# Export router
__all__ = ['router']