"""Notification Service
Handles sending notifications across various channels.
"""

from typing import Any, Dict, List, Optional
from enum import Enum
from datetime import datetime
from loguru import logger


class NotificationType(str, Enum):
    """Types of notifications"""
    EMAIL = "email"
    SMS = "sms"
    PUSH = "push"
    IN_APP = "in_app"
    WEBHOOK = "webhook"


class NotificationPriority(str, Enum):
    """Notification priority levels"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


class NotificationService:
    """Service for managing notifications across channels"""
    
    def __init__(self):
        self.queue = []
        logger.info("NotificationService initialized")
    
    async def send_notification(
        self,
        recipient: str,
        message: str,
        notification_type: NotificationType = NotificationType.EMAIL,
        priority: NotificationPriority = NotificationPriority.MEDIUM,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Send a notification to a recipient"""
        
        notification = {
            "id": f"notif_{datetime.now().timestamp()}",
            "recipient": recipient,
            "message": message,
            "type": notification_type,
            "priority": priority,
            "metadata": metadata or {},
            "status": "sent",
            "timestamp": datetime.now().isoformat()
        }
        
        logger.info(f"Sending {notification_type} notification to {recipient}")
        self.queue.append(notification)
        
        return notification
    
    async def send_bulk_notifications(
        self,
        recipients: List[str],
        message: str,
        notification_type: NotificationType = NotificationType.EMAIL
    ) -> Dict[str, Any]:
        """Send notifications to multiple recipients"""
        
        results = {
            "total": len(recipients),
            "sent": 0,
            "failed": 0,
            "notifications": []
        }
        
        for recipient in recipients:
            try:
                notif = await self.send_notification(
                    recipient=recipient,
                    message=message,
                    notification_type=notification_type
                )
                results["sent"] += 1
                results["notifications"].append(notif)
            except Exception as e:
                logger.error(f"Failed to send notification to {recipient}: {e}")
                results["failed"] += 1
        
        return results
    
    async def send_campaign_alert(
        self,
        campaign_id: str,
        alert_type: str,
        message: str,
        recipients: List[str]
    ) -> Dict[str, Any]:
        """Send campaign-related alerts"""
        
        metadata = {
            "campaign_id": campaign_id,
            "alert_type": alert_type
        }
        
        results = []
        for recipient in recipients:
            result = await self.send_notification(
                recipient=recipient,
                message=f"Campaign Alert [{alert_type}]: {message}",
                notification_type=NotificationType.EMAIL,
                priority=NotificationPriority.HIGH,
                metadata=metadata
            )
            results.append(result)
        
        return {
            "campaign_id": campaign_id,
            "alert_type": alert_type,
            "recipients_notified": len(results),
            "notifications": results
        }
    
    async def send_system_notification(
        self,
        message: str,
        priority: NotificationPriority = NotificationPriority.MEDIUM
    ) -> Dict[str, Any]:
        """Send system-wide notification"""
        
        return await self.send_notification(
            recipient="system",
            message=message,
            notification_type=NotificationType.IN_APP,
            priority=priority,
            metadata={"system": True}
        )
    
    async def get_notification_status(
        self,
        notification_id: str
    ) -> Optional[Dict[str, Any]]:
        """Get status of a notification"""
        
        for notif in self.queue:
            if notif.get("id") == notification_id:
                return notif
        return None
    
    async def mark_as_read(
        self,
        notification_id: str
    ) -> bool:
        """Mark notification as read"""
        
        for notif in self.queue:
            if notif.get("id") == notification_id:
                notif["read"] = True
                notif["read_at"] = datetime.now().isoformat()
                return True
        return False


# Global service instance
notification_service = NotificationService()

# Export
__all__ = [
    "NotificationService",
    "NotificationType", 
    "NotificationPriority",
    "notification_service"
]