"""
Webhook API endpoints
"""

from typing import Dict, Any, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger

from core.database import get_db
from core.auth import get_current_user
from models import User, Workspace
from services.webhook_service import (
    webhook_service,
    WebhookEvent,
    WebhookStatus,
    WebhookDeliveryStatus,
    WebhookSubscription
)


router = APIRouter(prefix="/api/v1/webhooks")


@router.post("/subscriptions")
async def create_webhook_subscription(
    workspace_id: str,
    name: str,
    url: str,
    events: List[WebhookEvent],
    headers: Optional[Dict[str, str]] = None,
    metadata: Optional[Dict[str, Any]] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Create a new webhook subscription"""
    
    # Verify workspace access
    workspace = await db.get(Workspace, workspace_id)
    if not workspace or workspace.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    try:
        subscription = await webhook_service.create_subscription(
            workspace_id=workspace_id,
            name=name,
            url=url,
            events=events,
            headers=headers,
            metadata=metadata
        )
        
        return {
            "id": subscription.id,
            "name": subscription.name,
            "url": str(subscription.url),
            "events": [e.value for e in subscription.events],
            "secret": subscription.secret,
            "status": subscription.status.value,
            "created_at": subscription.created_at.isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error creating webhook subscription: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to create webhook subscription")


@router.get("/subscriptions")
async def list_webhook_subscriptions(
    workspace_id: str,
    status: Optional[WebhookStatus] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """List webhook subscriptions for a workspace"""
    
    # Verify workspace access
    workspace = await db.get(Workspace, workspace_id)
    if not workspace or workspace.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    subscriptions = await webhook_service.list_subscriptions(
        workspace_id=workspace_id,
        status=status
    )
    
    return {
        "total": len(subscriptions),
        "subscriptions": [
            {
                "id": sub.id,
                "name": sub.name,
                "url": str(sub.url),
                "events": [e.value for e in sub.events],
                "status": sub.status.value,
                "created_at": sub.created_at.isoformat(),
                "last_triggered_at": sub.last_triggered_at.isoformat() if sub.last_triggered_at else None,
                "failure_count": sub.failure_count
            }
            for sub in subscriptions
        ]
    }


@router.get("/subscriptions/{subscription_id}")
async def get_webhook_subscription(
    subscription_id: str,
    workspace_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Get a specific webhook subscription"""
    
    # Verify workspace access
    workspace = await db.get(Workspace, workspace_id)
    if not workspace or workspace.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    subscription = await webhook_service.get_subscription(subscription_id, workspace_id)
    if not subscription:
        raise HTTPException(status_code=404, detail="Webhook subscription not found")
    
    return {
        "id": subscription.id,
        "name": subscription.name,
        "url": str(subscription.url),
        "events": [e.value for e in subscription.events],
        "secret": subscription.secret,
        "headers": subscription.headers,
        "status": subscription.status.value,
        "created_at": subscription.created_at.isoformat(),
        "updated_at": subscription.updated_at.isoformat(),
        "last_triggered_at": subscription.last_triggered_at.isoformat() if subscription.last_triggered_at else None,
        "failure_count": subscription.failure_count,
        "metadata": subscription.metadata
    }


@router.put("/subscriptions/{subscription_id}")
async def update_webhook_subscription(
    subscription_id: str,
    workspace_id: str,
    name: Optional[str] = None,
    url: Optional[str] = None,
    events: Optional[List[WebhookEvent]] = None,
    headers: Optional[Dict[str, str]] = None,
    status: Optional[WebhookStatus] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Update a webhook subscription"""
    
    # Verify workspace access
    workspace = await db.get(Workspace, workspace_id)
    if not workspace or workspace.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    subscription = await webhook_service.update_subscription(
        subscription_id=subscription_id,
        workspace_id=workspace_id,
        name=name,
        url=url,
        events=events,
        headers=headers,
        status=status
    )
    
    if not subscription:
        raise HTTPException(status_code=404, detail="Webhook subscription not found")
    
    return {
        "id": subscription.id,
        "name": subscription.name,
        "url": str(subscription.url),
        "events": [e.value for e in subscription.events],
        "status": subscription.status.value,
        "updated_at": subscription.updated_at.isoformat()
    }


@router.delete("/subscriptions/{subscription_id}")
async def delete_webhook_subscription(
    subscription_id: str,
    workspace_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Delete a webhook subscription"""
    
    # Verify workspace access
    workspace = await db.get(Workspace, workspace_id)
    if not workspace or workspace.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    deleted = await webhook_service.delete_subscription(subscription_id, workspace_id)
    
    if not deleted:
        raise HTTPException(status_code=404, detail="Webhook subscription not found")
    
    return {"status": "deleted", "subscription_id": subscription_id}


@router.get("/deliveries")
async def list_webhook_deliveries(
    subscription_id: str,
    workspace_id: str,
    status: Optional[WebhookDeliveryStatus] = None,
    limit: int = Query(100, ge=1, le=1000),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """List webhook deliveries for a subscription"""
    
    # Verify workspace access
    workspace = await db.get(Workspace, workspace_id)
    if not workspace or workspace.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    # Verify subscription belongs to workspace
    subscription = await webhook_service.get_subscription(subscription_id, workspace_id)
    if not subscription:
        raise HTTPException(status_code=404, detail="Webhook subscription not found")
    
    deliveries = await webhook_service.list_deliveries(
        subscription_id=subscription_id,
        status=status,
        limit=limit
    )
    
    return {
        "total": len(deliveries),
        "deliveries": [
            {
                "id": delivery.id,
                "event": delivery.event.value,
                "status": delivery.status.value,
                "attempts": delivery.attempts,
                "response_status": delivery.response_status,
                "created_at": delivery.created_at.isoformat(),
                "delivered_at": delivery.delivered_at.isoformat() if delivery.delivered_at else None,
                "error_message": delivery.error_message
            }
            for delivery in deliveries
        ]
    }


@router.get("/deliveries/{delivery_id}")
async def get_webhook_delivery(
    delivery_id: str,
    workspace_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Get details of a specific webhook delivery"""
    
    # Verify workspace access
    workspace = await db.get(Workspace, workspace_id)
    if not workspace or workspace.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    delivery = await webhook_service.get_delivery(delivery_id)
    if not delivery:
        raise HTTPException(status_code=404, detail="Webhook delivery not found")
    
    # Verify delivery belongs to workspace
    if delivery.payload.get("workspace_id") != workspace_id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    return {
        "id": delivery.id,
        "subscription_id": delivery.subscription_id,
        "event": delivery.event.value,
        "payload": delivery.payload,
        "status": delivery.status.value,
        "attempts": delivery.attempts,
        "next_retry_at": delivery.next_retry_at.isoformat() if delivery.next_retry_at else None,
        "response_status": delivery.response_status,
        "response_body": delivery.response_body,
        "created_at": delivery.created_at.isoformat(),
        "delivered_at": delivery.delivered_at.isoformat() if delivery.delivered_at else None,
        "error_message": delivery.error_message
    }


@router.post("/deliveries/{delivery_id}/retry")
async def retry_webhook_delivery(
    delivery_id: str,
    workspace_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Manually retry a failed webhook delivery"""
    
    # Verify workspace access
    workspace = await db.get(Workspace, workspace_id)
    if not workspace or workspace.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    # Verify delivery belongs to workspace
    delivery = await webhook_service.get_delivery(delivery_id)
    if not delivery or delivery.payload.get("workspace_id") != workspace_id:
        raise HTTPException(status_code=404, detail="Webhook delivery not found")
    
    retried = await webhook_service.retry_delivery(delivery_id)
    
    return {
        "status": "retrying" if retried else "failed",
        "delivery_id": delivery_id
    }


@router.get("/events")
async def list_webhook_events() -> Dict[str, Any]:
    """List all available webhook events"""
    
    events = {}
    for event in WebhookEvent:
        category = event.value.split(".")[0]
        if category not in events:
            events[category] = []
        events[category].append({
            "name": event.value,
            "description": event.name.replace("_", " ").title()
        })
    
    return {"events": events}


@router.post("/test")
async def test_webhook(
    subscription_id: str,
    workspace_id: str,
    event: WebhookEvent = WebhookEvent.INTEGRATION_CONNECTED,
    payload: Optional[Dict[str, Any]] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Send a test webhook to verify configuration"""
    
    # Verify workspace access
    workspace = await db.get(Workspace, workspace_id)
    if not workspace or workspace.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    # Verify subscription
    subscription = await webhook_service.get_subscription(subscription_id, workspace_id)
    if not subscription:
        raise HTTPException(status_code=404, detail="Webhook subscription not found")
    
    # Send test webhook
    test_payload = payload or {
        "test": True,
        "message": "This is a test webhook",
        "subscription_id": subscription_id
    }
    
    delivery_ids = await webhook_service.trigger_event(
        workspace_id=workspace_id,
        event=event,
        payload=test_payload,
        user_id=str(current_user.id)
    )
    
    return {
        "status": "sent",
        "delivery_ids": delivery_ids,
        "event": event.value
    }


@router.get("/statistics/{workspace_id}")
async def get_webhook_statistics(
    workspace_id: str,
    subscription_id: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Get webhook statistics for a workspace or subscription"""
    
    # Verify workspace access
    workspace = await db.get(Workspace, workspace_id)
    if not workspace or workspace.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    stats = await webhook_service.get_statistics(
        workspace_id=workspace_id,
        subscription_id=subscription_id
    )
    
    return stats


@router.post("/verify")
async def verify_webhook_signature(
    request: Request,
    secret: str,
    signature_header: str = "X-HODOS-Signature"
) -> Dict[str, Any]:
    """Verify a webhook signature (for webhook receivers)"""
    
    # Get signature from header
    signature = request.headers.get(signature_header)
    if not signature:
        raise HTTPException(status_code=400, detail="Missing signature header")
    
    # Get raw body
    body = await request.body()
    
    # Verify signature
    valid = await webhook_service.verify_signature(
        secret=secret,
        payload=body.decode(),
        signature=signature
    )
    
    return {
        "valid": valid,
        "signature": signature
    }