"""Integration API Endpoints.

Handles third-party service integrations.
"""

from typing import Any

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from api.auth import get_current_user as get_current_active_user
from core.database import get_db
from core.permissions import Permission, check_resource_permission
from models import User
from models.integrations import Integration, IntegrationStatus
from services.integration_service import IntegrationService

router = APIRouter()


# Request/Response Models


class ZapierSetupRequest(BaseModel):
    """Request to setup Zapier integration."""

    workspace_id: str


class ZapierSetupResponse(BaseModel):
    """Response for Zapier setup."""

    app_key: str
    webhook_url: str
    auth_url: str
    triggers: list[dict[str, Any]]
    actions: list[dict[str, Any]]


class SlackOAuthRequest(BaseModel):
    """Slack OAuth callback request."""

    workspace_id: str
    code: str
    state: str | None = None


class SlackIntegrationResponse(BaseModel):
    """Slack integration response."""

    workspace_name: str
    bot_user_id: str
    channels: list[dict[str, str]]


class CRMSetupRequest(BaseModel):
    """CRM integration setup request."""

    workspace_id: str
    crm_type: str = Field(..., pattern="^(salesforce|hubspot|pipedrive)$")
    credentials: dict[str, Any]
    sync_config: dict[str, Any] | None = None


class CRMSetupResponse(BaseModel):
    """CRM setup response."""

    crm_type: str
    connection_id: str
    sync_enabled: bool
    field_mappings: dict[str, Any]


class WebhookCreateRequest(BaseModel):
    """Create webhook request."""

    workspace_id: str
    name: str
    url: str
    events: list[str]
    secret: str | None = None
    headers: dict[str, str] | None = None


class WebhookResponse(BaseModel):
    """Webhook response."""

    integration_id: str
    webhook_url: str
    webhook_secret: str
    events: list[str]


class IntegrationListResponse(BaseModel):
    """List of integrations."""

    integrations: list[dict[str, Any]]
    total: int


class WebhookEventRequest(BaseModel):
    """Webhook event trigger request."""

    event_type: str
    data: dict[str, Any]


# Zapier Endpoints


@router.post("/zapier/setup", response_model=ZapierSetupResponse)
async def setup_zapier_integration(
    request: ZapierSetupRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Setup Zapier integration for workspace."""
    # Verify workspace access
    if not await check_resource_permission(
        current_user,
        "workspace",
        request.workspace_id,
        Permission.WORKSPACE_MANAGE,
        db,
    ):
        raise HTTPException(status_code=403, detail="Access denied to workspace")

    async with IntegrationService() as service:
        result = await service.setup_zapier_integration(
            workspace_id=request.workspace_id,
            db=db,
        )

    return ZapierSetupResponse(**result)


@router.post("/zapier/webhook/{app_key}")
async def handle_zapier_webhook(
    app_key: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """Handle incoming Zapier webhook."""
    data = await request.json()
    event_type = data.get("event")

    async with IntegrationService() as service:
        result = await service.handle_zapier_webhook(
            app_key=app_key,
            event_type=event_type,
            data=data,
            db=db,
        )

    return result


@router.get("/zapier/auth")
async def zapier_auth_page():
    """Zapier authentication page."""
    # This would return an HTML page for Zapier OAuth flow
    # In production, this would be a proper OAuth implementation

    return {
        "message": "Zapier authentication page",
        "instructions": "Use the app key and secret from setup",
    }


# Slack Endpoints


@router.post("/slack/setup", response_model=SlackIntegrationResponse)
async def setup_slack_integration(
    request: SlackOAuthRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Complete Slack OAuth and setup integration."""
    # Verify workspace access
    if not await check_resource_permission(
        current_user,
        "workspace",
        request.workspace_id,
        Permission.WORKSPACE_MANAGE,
        db,
    ):
        raise HTTPException(status_code=403, detail="Access denied to workspace")

    async with IntegrationService() as service:
        result = await service.setup_slack_integration(
            workspace_id=request.workspace_id,
            oauth_code=request.code,
            db=db,
        )

    return SlackIntegrationResponse(**result)


@router.get("/slack/oauth/redirect")
async def slack_oauth_redirect(
    code: str,
    state: str,
    db: AsyncSession = Depends(get_db),
):
    """Slack OAuth redirect handler."""
    # In production, decode state to get workspace_id and user info
    # For demo, using a placeholder

    return {
        "message": "Slack OAuth successful",
        "code": code,
        "next_step": "Call POST /api/v1/integrations/slack/setup with this code",
    }


@router.post("/slack/events")
async def handle_slack_events(
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """Handle Slack event callbacks."""
    data = await request.json()

    async with IntegrationService() as service:
        result = await service.handle_slack_event(
            event_data=data,
            db=db,
        )

    return result


@router.post("/slack/{workspace_id}/message")
async def send_slack_message(
    workspace_id: str,
    channel: str,
    text: str,
    attachments: list[dict] | None = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Send message to Slack channel."""
    # Find Slack workspace by HODOS workspace ID
    # Verify workspace access
    if not await check_resource_permission(
        current_user,
        "workspace",
        workspace_id,
        Permission.WORKSPACE_VIEW,
        db,
    ):
        raise HTTPException(status_code=403, detail="Access denied to workspace")

    async with IntegrationService() as service:
        success = await service.send_slack_notification(
            slack_workspace_id=workspace_id,  # This would be the Slack workspace ID
            channel=channel,
            text=text,
            attachments=attachments,
            db=db,
        )

    if not success:
        raise HTTPException(status_code=500, detail="Failed to send Slack message")

    return {"success": True, "message": "Message sent to Slack"}


# CRM Endpoints


@router.post("/crm/setup", response_model=CRMSetupResponse)
async def setup_crm_integration(
    request: CRMSetupRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Setup CRM integration."""
    # Verify workspace access
    if not await check_resource_permission(
        current_user,
        "workspace",
        request.workspace_id,
        Permission.WORKSPACE_MANAGE,
        db,
    ):
        raise HTTPException(status_code=403, detail="Access denied to workspace")

    async with IntegrationService() as service:
        result = await service.setup_crm_integration(
            workspace_id=request.workspace_id,
            crm_type=request.crm_type,
            credentials=request.credentials,
            db=db,
        )

    return CRMSetupResponse(**result)


@router.post("/crm/{connection_id}/sync")
async def sync_crm_data(
    connection_id: str,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Trigger CRM data sync."""

    # Run sync in background
    async def run_sync():
        async with IntegrationService() as service:
            await service.sync_crm_data(connection_id, db)

    background_tasks.add_task(run_sync)

    return {
        "message": "CRM sync started",
        "connection_id": connection_id,
    }


@router.get("/crm/{connection_id}/status")
async def get_crm_sync_status(
    connection_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get CRM sync status."""
    # Get connection details and verify workspace access
    result = await db.execute(
        select(Integration).where(Integration.id == connection_id),
    )
    integration = result.scalar_one_or_none()

    if not integration:
        raise HTTPException(status_code=404, detail="Integration not found")

    # Verify workspace access
    if not await check_resource_permission(
        current_user,
        "workspace",
        str(integration.workspace_id),
        Permission.WORKSPACE_VIEW,
        db,
    ):
        raise HTTPException(status_code=403, detail="Access denied to workspace")

    return {
        "connection_id": connection_id,
        "last_sync": integration.last_sync_at.isoformat()
        if integration.last_sync_at
        else None,
        "status": integration.status,
        "records_synced": integration.metadata.get("records_synced", 0)
        if integration.metadata
        else 0,
    }


# Webhook Endpoints


@router.post("/webhooks/create", response_model=WebhookResponse)
async def create_webhook(
    request: WebhookCreateRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Create custom webhook integration."""
    async with IntegrationService() as service:
        result = await service.create_webhook(
            workspace_id=request.workspace_id,
            name=request.name,
            url=request.url,
            events=request.events,
            secret=request.secret,
            db=db,
        )

    return WebhookResponse(**result)


@router.post("/webhooks/{workspace_id}/trigger")
async def trigger_webhook_event(
    workspace_id: str,
    request: WebhookEventRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Trigger webhook event for testing."""

    async def send_webhooks():
        async with IntegrationService() as service:
            await service.trigger_webhook(
                workspace_id=workspace_id,
                event_type=request.event_type,
                data=request.data,
                db=db,
            )

    background_tasks.add_task(send_webhooks)

    return {
        "message": "Webhook event triggered",
        "event_type": request.event_type,
    }


# General Integration Endpoints


@router.get("/list/{workspace_id}", response_model=IntegrationListResponse)
async def list_integrations(
    workspace_id: str,
    integration_type: str | None = None,
    status: str | None = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """List all integrations for workspace."""
    query = db.query(Integration).filter(
        Integration.workspace_id == workspace_id,
    )

    if integration_type:
        query = query.filter(Integration.type == integration_type)

    if status:
        query = query.filter(Integration.status == status)

    integrations = await db.execute(query)
    results = integrations.scalars().all()

    return IntegrationListResponse(
        integrations=[
            {
                "id": str(i.id),
                "type": i.type,
                "name": i.name,
                "status": i.status,
                "created_at": i.created_at.isoformat(),
                "last_sync_at": i.last_sync_at.isoformat() if i.last_sync_at else None,
            }
            for i in results
        ],
        total=len(results),
    )


@router.delete("/{integration_id}")
async def delete_integration(
    integration_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Delete an integration."""
    result = await db.execute(
        db.query(Integration).filter(Integration.id == integration_id),
    )
    integration = result.scalar_one_or_none()

    if not integration:
        raise HTTPException(status_code=404, detail="Integration not found")

    # Verify user has permission to delete integration
    if not await check_resource_permission(
        current_user,
        "workspace",
        str(integration.workspace_id),
        Permission.WORKSPACE_MANAGE,
        db,
    ):
        raise HTTPException(status_code=403, detail="Access denied to workspace")

    integration.status = IntegrationStatus.INACTIVE
    integration.is_active = False
    await db.commit()

    return {"message": "Integration deleted", "id": integration_id}


@router.put("/{integration_id}/toggle")
async def toggle_integration(
    integration_id: str,
    enabled: bool,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Enable or disable an integration."""
    result = await db.execute(
        db.query(Integration).filter(Integration.id == integration_id),
    )
    integration = result.scalar_one_or_none()

    if not integration:
        raise HTTPException(status_code=404, detail="Integration not found")

    integration.is_active = enabled
    integration.status = (
        IntegrationStatus.ACTIVE if enabled else IntegrationStatus.INACTIVE
    )
    await db.commit()

    return {
        "message": f"Integration {'enabled' if enabled else 'disabled'}",
        "id": integration_id,
        "status": integration.status,
    }


# Testing endpoints for demo


@router.get("/test/available")
async def get_available_integrations():
    """Get list of available integrations."""
    integrations = [
        {
            "type": "zapier",
            "name": "Zapier",
            "description": "Connect to 5000+ apps",
            "features": ["triggers", "actions", "multi-step workflows"],
            "setup_required": ["workspace_id"],
        },
        {
            "type": "slack",
            "name": "Slack",
            "description": "Real-time notifications and alerts",
            "features": ["notifications", "slash commands", "interactive messages"],
            "setup_required": ["oauth"],
        },
        {
            "type": "salesforce",
            "name": "Salesforce",
            "description": "CRM synchronization",
            "features": ["contact sync", "campaign sync", "lead tracking"],
            "setup_required": ["instance_url", "access_token"],
        },
        {
            "type": "hubspot",
            "name": "HubSpot",
            "description": "Marketing automation sync",
            "features": ["contact sync", "deal tracking", "email campaigns"],
            "setup_required": ["api_key"],
        },
        {
            "type": "webhook",
            "name": "Custom Webhooks",
            "description": "Send events to any URL",
            "features": ["custom events", "HMAC signatures", "retry logic"],
            "setup_required": ["url", "events"],
        },
    ]

    return {"integrations": integrations}
