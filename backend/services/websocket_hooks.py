"""
WebSocket Integration Hooks
Automatically send real-time updates when data changes
"""

from typing import Dict, Any, Optional, List
from datetime import datetime
import asyncio

from backend.core.websocket import WebSocketService, MessageType
from backend.core.logging import logger


class WebSocketHooks:
    """Hooks for sending WebSocket updates"""
    
    @staticmethod
    async def campaign_created(workspace_id: str, campaign: Dict[str, Any]):
        """Notify when new campaign is created"""
        try:
            message = {
                "type": "campaign_created",
                "workspace_id": workspace_id,
                "campaign": {
                    "id": campaign.get("id"),
                    "name": campaign.get("name"),
                    "platform": campaign.get("platform"),
                    "status": campaign.get("status"),
                    "budget": campaign.get("budget")
                },
                "timestamp": datetime.utcnow().isoformat()
            }
            
            from backend.core.websocket import manager
            await manager.send_workspace_message(message, workspace_id)
            
        except Exception as e:
            logger.error(f"Failed to send campaign_created notification: {e}")
    
    @staticmethod
    async def campaign_metrics_updated(
        workspace_id: str,
        campaign_id: str,
        metrics: Dict[str, Any]
    ):
        """Send real-time campaign metrics update"""
        try:
            await WebSocketService.send_campaign_metrics(
                workspace_id=workspace_id,
                campaign_id=campaign_id,
                metrics=metrics
            )
        except Exception as e:
            logger.error(f"Failed to send campaign metrics: {e}")
    
    @staticmethod
    async def campaign_status_changed(
        workspace_id: str,
        campaign_id: str,
        old_status: str,
        new_status: str,
        reason: Optional[str] = None
    ):
        """Notify when campaign status changes"""
        try:
            message = {
                "type": MessageType.CAMPAIGN_STATUS,
                "workspace_id": workspace_id,
                "campaign_id": campaign_id,
                "old_status": old_status,
                "new_status": new_status,
                "reason": reason,
                "timestamp": datetime.utcnow().isoformat()
            }
            
            from backend.core.websocket import manager
            await manager.send_workspace_message(message, workspace_id)
            
        except Exception as e:
            logger.error(f"Failed to send campaign status change: {e}")
    
    @staticmethod
    async def campaign_alert(
        workspace_id: str,
        campaign_id: str,
        alert_type: str,
        severity: str,
        title: str,
        message: str,
        details: Optional[Dict[str, Any]] = None
    ):
        """Send campaign alert notification"""
        try:
            alert_message = {
                "type": MessageType.CAMPAIGN_ALERT,
                "workspace_id": workspace_id,
                "campaign_id": campaign_id,
                "alert": {
                    "type": alert_type,  # budget_exceeded, performance_drop, etc.
                    "severity": severity,  # low, medium, high, critical
                    "title": title,
                    "message": message,
                    "details": details or {}
                },
                "timestamp": datetime.utcnow().isoformat()
            }
            
            from backend.core.websocket import manager
            await manager.send_workspace_message(alert_message, workspace_id)
            
        except Exception as e:
            logger.error(f"Failed to send campaign alert: {e}")
    
    @staticmethod
    async def agent_task_started(
        workspace_id: str,
        agent_id: str,
        task_type: str,
        task_details: Dict[str, Any]
    ):
        """Notify when AI agent starts a task"""
        try:
            message = {
                "type": MessageType.AGENT_TASK,
                "workspace_id": workspace_id,
                "agent_id": agent_id,
                "task": {
                    "type": task_type,
                    "status": "started",
                    "details": task_details
                },
                "timestamp": datetime.utcnow().isoformat()
            }
            
            from backend.core.websocket import manager
            await manager.send_workspace_message(message, workspace_id)
            
        except Exception as e:
            logger.error(f"Failed to send agent task notification: {e}")
    
    @staticmethod
    async def agent_task_completed(
        workspace_id: str,
        agent_id: str,
        task_type: str,
        results: Dict[str, Any]
    ):
        """Notify when AI agent completes a task"""
        try:
            message = {
                "type": MessageType.AGENT_TASK,
                "workspace_id": workspace_id,
                "agent_id": agent_id,
                "task": {
                    "type": task_type,
                    "status": "completed",
                    "results": results
                },
                "timestamp": datetime.utcnow().isoformat()
            }
            
            from backend.core.websocket import manager
            await manager.send_workspace_message(message, workspace_id)
            
        except Exception as e:
            logger.error(f"Failed to send agent task completion: {e}")
    
    @staticmethod
    async def agent_insight_generated(
        workspace_id: str,
        agent_id: str,
        insight_type: str,
        title: str,
        description: str,
        recommendations: List[Dict[str, Any]],
        priority: str = "medium"
    ):
        """Send AI-generated insight"""
        try:
            message = {
                "type": MessageType.AGENT_INSIGHT,
                "workspace_id": workspace_id,
                "agent_id": agent_id,
                "insight": {
                    "type": insight_type,
                    "title": title,
                    "description": description,
                    "recommendations": recommendations,
                    "priority": priority
                },
                "timestamp": datetime.utcnow().isoformat()
            }
            
            from backend.core.websocket import manager
            await manager.send_workspace_message(message, workspace_id)
            
        except Exception as e:
            logger.error(f"Failed to send agent insight: {e}")
    
    @staticmethod
    async def conversion_event(
        workspace_id: str,
        campaign_id: str,
        conversion_type: str,
        value: float,
        currency: str = "USD",
        details: Optional[Dict[str, Any]] = None
    ):
        """Send real-time conversion event"""
        try:
            conversion_data = {
                "type": conversion_type,
                "value": value,
                "currency": currency,
                "details": details or {}
            }
            
            await WebSocketService.send_conversion_event(
                workspace_id=workspace_id,
                campaign_id=campaign_id,
                conversion_data=conversion_data
            )
            
        except Exception as e:
            logger.error(f"Failed to send conversion event: {e}")
    
    @staticmethod
    async def user_notification(
        user_id: str,
        title: str,
        message: str,
        level: str = "info",
        action_type: Optional[str] = None,
        action_url: Optional[str] = None
    ):
        """Send notification to specific user"""
        try:
            action = None
            if action_type and action_url:
                action = {
                    "type": action_type,
                    "url": action_url,
                    "label": "View"
                }
            
            await WebSocketService.send_notification(
                user_id=user_id,
                title=title,
                message=message,
                level=level,
                action=action
            )
            
        except Exception as e:
            logger.error(f"Failed to send user notification: {e}")
    
    @staticmethod
    async def workspace_activity(
        workspace_id: str,
        user_id: str,
        activity_type: str,
        description: str,
        entity_type: Optional[str] = None,
        entity_id: Optional[str] = None
    ):
        """Send workspace activity update"""
        try:
            message = {
                "type": MessageType.USER_ACTIVITY,
                "workspace_id": workspace_id,
                "activity": {
                    "user_id": user_id,
                    "type": activity_type,
                    "description": description,
                    "entity_type": entity_type,
                    "entity_id": entity_id
                },
                "timestamp": datetime.utcnow().isoformat()
            }
            
            from backend.core.websocket import manager
            await manager.send_workspace_message(message, workspace_id)
            
        except Exception as e:
            logger.error(f"Failed to send workspace activity: {e}")
    
    @staticmethod
    async def analytics_update(
        workspace_id: str,
        update_type: str,
        data: Dict[str, Any]
    ):
        """Send analytics data update"""
        try:
            message = {
                "type": MessageType.ANALYTICS_UPDATE,
                "workspace_id": workspace_id,
                "update_type": update_type,
                "data": data,
                "timestamp": datetime.utcnow().isoformat()
            }
            
            from backend.core.websocket import manager
            await manager.send_workspace_message(message, workspace_id)
            
        except Exception as e:
            logger.error(f"Failed to send analytics update: {e}")
    
    @staticmethod
    async def system_maintenance(
        title: str,
        message: str,
        start_time: datetime,
        end_time: datetime,
        affected_services: List[str]
    ):
        """Broadcast system maintenance notification"""
        try:
            await WebSocketService.broadcast_system_alert(
                title=title,
                message=f"{message}. Maintenance window: {start_time.isoformat()} - {end_time.isoformat()}. Affected services: {', '.join(affected_services)}",
                severity="warning"
            )
            
        except Exception as e:
            logger.error(f"Failed to send system maintenance alert: {e}")


# Batch update helper
async def send_batch_metrics(updates: List[Dict[str, Any]]):
    """Send multiple metric updates efficiently"""
    tasks = []
    
    for update in updates:
        task = WebSocketHooks.campaign_metrics_updated(
            workspace_id=update["workspace_id"],
            campaign_id=update["campaign_id"],
            metrics=update["metrics"]
        )
        tasks.append(task)
    
    await asyncio.gather(*tasks, return_exceptions=True)


# Export
__all__ = ['WebSocketHooks', 'send_batch_metrics']