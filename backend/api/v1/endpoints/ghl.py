"""GoHighLevel API Endpoints.

This module provides REST API endpoints for GHL integration:
- Campaign management via GHL workflows
- Contact synchronization
- Conversation management
- Workflow automation
- Webhook handling
"""

from datetime import datetime
from typing import Any

import httpx
from fastapi import (
    APIRouter,
    Body,
    Depends,
    Header,
    HTTPException,
    Query,
    Request,
)
from fastapi.responses import JSONResponse
from loguru import logger
from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from ....agents.ghl_automation_agent import GHLAutomationAgent
from ....core.config import settings
from ....core.database import get_db
from ....core.monitoring import track_request
from ....core.security import get_current_user
from ....models.ghl_integration import (
    CampaignStatus,
    GHLCampaign,
    GHLContact,
    GHLMessage,
    GHLWorkflow,
    MessageStatus,
)
from ....models.user import User
from ....schemas.ghl import (
    GHLAnalyticsResponse,
    GHLCampaignCreate,
    GHLCampaignResponse,
    GHLContactResponse,
    GHLConversationResponse,
    GHLMessageResponse,
    GHLMessageSend,
    GHLSyncResponse,
    GHLWorkflowCreate,
    GHLWorkflowResponse,
)
from ....schemas.gohighlevel import (
    GHLAppointmentCreate,
    GHLAppointmentResponse,
    GHLContactResponse as GHLContactDetailResponse,
    GHLContactSync,
    GHLNoteCreate,
    GHLOpportunityCreate,
    GHLOpportunityResponse,
    GHLOpportunityUpdate,
    GHLTaskCreate,
    GHLWorkflowDesign,
    GHLWorkflowResponse as GHLWorkflowDetailResponse,
    GHLWorkflowTrigger,
)
from ....services.ghl_service import GHLService

router = APIRouter()


# Campaign endpoints

@router.post("/campaigns", response_model=GHLCampaignResponse)
@track_request
async def create_ghl_campaign(
    campaign: GHLCampaignCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create a new SMS campaign via GHL."""
    ghl_service = GHLService(db)

    try:
        campaign_obj = await ghl_service.create_campaign(
            workspace_id=current_user.active_workspace_id,
            name=campaign.name,
            message=campaign.message,
            workflow_id=campaign.workflow_id,
            tags=campaign.tags,
            schedule_time=campaign.schedule_time,
            segment_filters=campaign.segment_filters,
        )

        return GHLCampaignResponse.from_orm(campaign_obj)

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/campaigns", response_model=list[GHLCampaignResponse])
async def list_ghl_campaigns(
    status: CampaignStatus | None = None,
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List GHL campaigns."""
    query = select(GHLCampaign).where(
        GHLCampaign.workspace_id == current_user.active_workspace_id,
    )

    if status:
        query = query.where(GHLCampaign.status == status)

    query = query.offset(skip).limit(limit).order_by(GHLCampaign.created_at.desc())

    result = await db.execute(query)
    campaigns = result.scalars().all()

    return [GHLCampaignResponse.from_orm(c) for c in campaigns]


@router.get("/campaigns/{campaign_id}", response_model=GHLCampaignResponse)
async def get_ghl_campaign(
    campaign_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get GHL campaign details."""
    campaign = await db.get(GHLCampaign, campaign_id)

    if not campaign or campaign.workspace_id != current_user.active_workspace_id:
        raise HTTPException(status_code=404, detail="Campaign not found")

    return GHLCampaignResponse.from_orm(campaign)


@router.post("/campaigns/{campaign_id}/send")
@track_request
async def send_ghl_campaign(
    campaign_id: str,
    filters: dict[str, Any] | None = Body(None),
    test_mode: bool = Query(False),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Send SMS campaign through GHL workflows."""
    ghl_service = GHLService(db)

    campaign = await db.get(GHLCampaign, campaign_id)
    if not campaign or campaign.workspace_id != current_user.active_workspace_id:
        raise HTTPException(status_code=404, detail="Campaign not found")

    try:
        result = await ghl_service.send_campaign(
            campaign_id=campaign_id,
            contact_filters=filters,
            test_mode=test_mode,
        )

        return JSONResponse(content=result)

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/campaigns/{campaign_id}/analytics", response_model=GHLAnalyticsResponse)
async def get_campaign_analytics(
    campaign_id: str,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get campaign analytics from GHL."""
    ghl_service = GHLService(db)

    campaign = await db.get(GHLCampaign, campaign_id)
    if not campaign or campaign.workspace_id != current_user.active_workspace_id:
        raise HTTPException(status_code=404, detail="Campaign not found")

    analytics = await ghl_service.get_campaign_analytics(
        campaign_id=campaign_id,
        start_date=start_date,
        end_date=end_date,
    )

    return GHLAnalyticsResponse(**analytics)


# Contact endpoints

@router.post("/contacts/sync", response_model=GHLSyncResponse)
@track_request
async def sync_ghl_contacts(
    tags: list[str] | None = Body(None),
    custom_fields: dict[str, Any] | None = Body(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Sync contacts from GHL CRM."""
    ghl_service = GHLService(db)

    try:
        result = await ghl_service.sync_contacts(
            workspace_id=current_user.active_workspace_id,
            tags=tags,
            custom_fields=custom_fields,
        )

        return GHLSyncResponse(**result)

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/contacts", response_model=list[GHLContactResponse])
async def list_ghl_contacts(
    tags: list[str] | None = Query(None),
    search: str | None = None,
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List GHL contacts."""
    query = select(GHLContact).where(
        GHLContact.workspace_id == current_user.active_workspace_id,
    )

    if tags:
        query = query.where(GHLContact.tags.contains(tags))

    if search:
        search_filter = or_(
            GHLContact.first_name.ilike(f"%{search}%"),
            GHLContact.last_name.ilike(f"%{search}%"),
            GHLContact.email.ilike(f"%{search}%"),
            GHLContact.phone.ilike(f"%{search}%"),
        )
        query = query.where(search_filter)

    query = query.offset(skip).limit(limit).order_by(GHLContact.created_at.desc())

    result = await db.execute(query)
    contacts = result.scalars().all()

    return [GHLContactResponse.from_orm(c) for c in contacts]


@router.get("/contacts/{contact_id}", response_model=GHLContactResponse)
async def get_ghl_contact(
    contact_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get GHL contact details."""
    contact = await db.execute(
        select(GHLContact).where(
            and_(
                GHLContact.ghl_id == contact_id,
                GHLContact.workspace_id == current_user.active_workspace_id,
            ),
        ),
    )

    contact_obj = contact.scalar_one_or_none()
    if not contact_obj:
        raise HTTPException(status_code=404, detail="Contact not found")

    return GHLContactResponse.from_orm(contact_obj)


@router.post("/contacts/sync-single", response_model=GHLContactDetailResponse)
@track_request
async def sync_single_contact(
    contact: GHLContactSync,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Sync single contact with GoHighLevel."""
    ghl_service = GHLService(db)

    try:
        result = await ghl_service.sync_single_contact(
            workspace_id=current_user.active_workspace_id,
            contact_data=contact.dict(),
            custom_fields=contact.custom_fields,
        )

        return GHLContactDetailResponse(**result)

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/contacts/{contact_id}/activities")
async def get_contact_activities(
    contact_id: str,
    activity_types: list[str] | None = Query(None),
    limit: int = Query(100, le=500),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get contact activities from GoHighLevel."""
    ghl_service = GHLService(db)

    try:
        activities = await ghl_service.get_contact_activities(
            contact_id=contact_id,
            activity_types=activity_types,
            limit=limit,
        )

        return JSONResponse(content={"activities": activities})

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/contacts/{contact_id}/notes")
@track_request
async def add_note(
    contact_id: str,
    note: GHLNoteCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Add note to contact."""
    ghl_service = GHLService(db)

    try:
        result = await ghl_service.add_note(
            contact_id=contact_id,
            note=note.note,
            user_id=note.user_id,
        )

        return JSONResponse(content=result)

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Message endpoints

@router.post("/messages/send", response_model=GHLMessageResponse)
@track_request
async def send_single_message(
    message: GHLMessageSend,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Send single SMS via GHL."""
    ghl_service = GHLService(db)

    try:
        ghl_message = await ghl_service.send_single_sms(
            workspace_id=current_user.active_workspace_id,
            phone_number=message.phone_number,
            message=message.message,
            contact_id=message.contact_id,
        )

        return GHLMessageResponse.from_orm(ghl_message)

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/messages", response_model=list[GHLMessageResponse])
async def list_ghl_messages(
    campaign_id: str | None = None,
    contact_id: str | None = None,
    direction: str | None = None,
    status: MessageStatus | None = None,
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List GHL messages."""
    query = select(GHLMessage).where(
        GHLMessage.workspace_id == current_user.active_workspace_id,
    )

    if campaign_id:
        query = query.where(GHLMessage.campaign_id == campaign_id)

    if contact_id:
        query = query.where(GHLMessage.ghl_contact_id == contact_id)

    if direction:
        query = query.where(GHLMessage.direction == direction)

    if status:
        query = query.where(GHLMessage.status == status)

    query = query.offset(skip).limit(limit).order_by(GHLMessage.created_at.desc())

    result = await db.execute(query)
    messages = result.scalars().all()

    return [GHLMessageResponse.from_orm(m) for m in messages]


# Conversation endpoints

@router.get("/conversations", response_model=list[GHLConversationResponse])
async def get_ghl_conversations(
    contact_id: str | None = None,
    status: str | None = None,
    unread_only: bool = False,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get conversations from GHL."""
    ghl_service = GHLService(db)

    try:
        conversations = await ghl_service.get_conversations(
            workspace_id=current_user.active_workspace_id,
            contact_id=contact_id,
            status=status,
        )

        # Filter unread if requested
        if unread_only:
            conversations = [c for c in conversations if c.get("unreadCount", 0) > 0]

        return conversations

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Workflow endpoints

@router.post("/workflows", response_model=GHLWorkflowResponse)
@track_request
async def create_ghl_workflow(
    workflow: GHLWorkflowCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create a workflow in GHL."""
    ghl_service = GHLService(db)

    try:
        workflow_obj = await ghl_service.create_workflow(
            workspace_id=current_user.active_workspace_id,
            name=workflow.name,
            trigger_type=workflow.trigger_type,
            actions=workflow.actions,
        )

        return GHLWorkflowResponse.from_orm(workflow_obj)

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/workflows", response_model=list[GHLWorkflowResponse])
async def list_ghl_workflows(
    status: str | None = None,
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List GHL workflows."""
    query = select(GHLWorkflow).where(
        GHLWorkflow.workspace_id == current_user.active_workspace_id,
    )

    if status:
        query = query.where(GHLWorkflow.status == status)

    query = query.offset(skip).limit(limit).order_by(GHLWorkflow.created_at.desc())

    result = await db.execute(query)
    workflows = result.scalars().all()

    return [GHLWorkflowResponse.from_orm(w) for w in workflows]


@router.post("/workflows/trigger")
@track_request
async def trigger_workflow(
    trigger: GHLWorkflowTrigger,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Trigger a GoHighLevel workflow."""
    ghl_service = GHLService(db)

    try:
        result = await ghl_service.trigger_workflow(
            workflow_id=trigger.workflow_id,
            contact_id=trigger.contact_id,
            custom_data=trigger.custom_data,
        )

        return JSONResponse(content=result)

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/workflows/design", response_model=GHLWorkflowDetailResponse)
@track_request
async def design_workflow(
    design: GHLWorkflowDesign,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Design workflow using AI agent."""
    agent = GHLAutomationAgent()

    try:
        result = await agent.design_workflow(
            business_info=design.business_info,
            workflow_goal=design.workflow_goal,
            target_audience=design.target_audience,
            available_channels=design.available_channels,
        )

        return GHLWorkflowDetailResponse(**result)

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Opportunity Management

@router.post("/opportunities", response_model=GHLOpportunityResponse)
@track_request
async def create_opportunity(
    opportunity: GHLOpportunityCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create opportunity in GoHighLevel."""
    ghl_service = GHLService(db)

    try:
        result = await ghl_service.create_opportunity(
            contact_id=opportunity.contact_id,
            pipeline_id=opportunity.pipeline_id,
            stage_id=opportunity.stage_id,
            name=opportunity.name,
            value=opportunity.value,
            custom_fields=opportunity.custom_fields,
        )

        return GHLOpportunityResponse(**result)

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/opportunities/{opportunity_id}/stage")
async def update_opportunity_stage(
    opportunity_id: str,
    update: GHLOpportunityUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Update opportunity stage."""
    ghl_service = GHLService(db)

    try:
        result = await ghl_service.update_opportunity_stage(
            opportunity_id=opportunity_id,
            new_stage_id=update.stage_id,
            notes=update.notes,
        )

        return JSONResponse(content=result)

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Appointment Management

@router.post("/appointments", response_model=GHLAppointmentResponse)
@track_request
async def schedule_appointment(
    appointment: GHLAppointmentCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Schedule appointment in GoHighLevel."""
    ghl_service = GHLService(db)

    try:
        result = await ghl_service.schedule_appointment(
            contact_id=appointment.contact_id,
            calendar_id=appointment.calendar_id,
            start_time=appointment.start_time,
            duration_minutes=appointment.duration_minutes,
            title=appointment.title,
            notes=appointment.notes,
        )

        return GHLAppointmentResponse(**result)

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Task Management

@router.post("/tasks")
@track_request
async def create_task(
    task: GHLTaskCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create task in GoHighLevel."""
    ghl_service = GHLService(db)

    try:
        result = await ghl_service.create_task(
            contact_id=task.contact_id,
            title=task.title,
            description=task.description,
            due_date=task.due_date,
            assigned_to=task.assigned_to,
        )

        return JSONResponse(content=result)

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Webhook endpoints

@router.post("/webhook")
async def handle_ghl_webhook(
    request: Request,
    x_ghl_signature: str | None = Header(None),
    db: AsyncSession = Depends(get_db),
):
    """Handle GHL webhooks."""
    ghl_service = GHLService(db)

    # Get webhook data
    webhook_data = await request.json()
    webhook_type = webhook_data.get("type", "unknown")

    try:
        result = await ghl_service.process_webhook(
            webhook_data=webhook_data,
            webhook_type=webhook_type,
            signature=x_ghl_signature,
        )

        return JSONResponse(content={"status": "success", "result": result})

    except ValueError as e:
        # Invalid signature
        raise HTTPException(status_code=401, detail=str(e))
    except Exception as e:
        # Log error but return 200 to prevent webhook retries
        logger.error(f"Webhook processing error: {e}")
        return JSONResponse(
            content={"status": "error", "message": str(e)},
            status_code=200,
        )


# Email campaign endpoints

@router.post("/email-campaigns", response_model=GHLCampaignResponse)
@track_request
async def create_ghl_email_campaign(
    campaign: GHLCampaignCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create a new email campaign via GHL."""
    ghl_service = GHLService(db)

    try:
        # Extract email-specific fields
        email_data = {
            "workspace_id": current_user.active_workspace_id,
            "name": campaign.name,
            "subject": campaign.message.split("\n")[0] if "\n" in campaign.message else "Your Email Subject",
            "content": campaign.message,
            "from_email": campaign.segment_filters.get("from_email", "hello@example.com") if campaign.segment_filters else "hello@example.com",
            "reply_to": campaign.segment_filters.get("reply_to") if campaign.segment_filters else None,
            "tags": campaign.tags,
            "segment_filters": campaign.segment_filters,
            "schedule_time": campaign.schedule_time,
        }

        result = await ghl_service.create_email_campaign(**email_data)
        return GHLCampaignResponse.from_orm(result["campaign"])

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/email-campaigns/{campaign_id}/send")
@track_request
async def send_ghl_email_campaign(
    campaign_id: str,
    filters: dict[str, Any] | None = Body(None),
    test_mode: bool = Query(False),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Send email campaign through GHL."""
    ghl_service = GHLService(db)

    campaign = await db.get(GHLCampaign, campaign_id)
    if not campaign or campaign.workspace_id != current_user.active_workspace_id:
        raise HTTPException(status_code=404, detail="Campaign not found")

    try:
        result = await ghl_service.send_email_campaign(
            campaign_id=campaign_id,
            contact_filters=filters,
            test_mode=test_mode,
        )

        return JSONResponse(content=result)

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/email-campaigns/generate-content")
@track_request
async def generate_email_content(
    business_info: dict[str, Any] = Body(...),
    campaign_goal: str = Body(...),
    target_audience: str = Body(...),
    tone: str = Body("professional"),
    include_images: bool = Body(False),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Generate AI-optimized email content."""
    ghl_service = GHLService(db)

    try:
        content = await ghl_service.generate_email_content(
            business_info=business_info,
            campaign_goal=campaign_goal,
            target_audience=target_audience,
            tone=tone,
            include_images=include_images,
        )

        return JSONResponse(content={
            "status": "success",
            "content": content,
        })

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/email-campaigns/ai/nurture-sequence")
@track_request
async def create_ai_nurture_sequence(
    workspace_id: str = Body(...),
    lead_source: str = Body(...),
    product_info: dict[str, Any] = Body(...),
    sequence_length: int = Body(7),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create AI-powered email nurture sequence."""
    from ....agents.ghl_email_agent import GHLEmailAgent

    email_agent = GHLEmailAgent(db)

    try:
        result = await email_agent.create_nurture_sequence(
            workspace_id=workspace_id,
            lead_source=lead_source,
            product_info=product_info,
            sequence_length=sequence_length,
        )

        return JSONResponse(content=result)

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/email-campaigns/ai/launch-complete")
@track_request
async def launch_complete_email_campaign(
    business_profile: dict[str, Any] = Body(...),
    campaign_config: dict[str, Any] = Body(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Launch complete AI-powered email marketing campaign."""
    from ....agents.ghl_email_agent import GHLEmailAutomationAgent

    automation_agent = GHLEmailAutomationAgent(db)

    # Add current workspace to config
    campaign_config["workspace_id"] = current_user.active_workspace_id

    try:
        result = await automation_agent.launch_complete_email_campaign(
            business_profile=business_profile,
            campaign_config=campaign_config,
        )

        return JSONResponse(content=result)

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Configuration endpoints

@router.get("/pipelines")
async def get_pipelines(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get all pipelines from GoHighLevel."""
    ghl_service = GHLService(db)

    try:
        pipelines = await ghl_service.get_pipelines()
        return JSONResponse(content={"pipelines": pipelines})

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/calendars")
async def get_calendars(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get all calendars from GoHighLevel."""
    ghl_service = GHLService(db)

    try:
        calendars = await ghl_service.get_calendars()
        return JSONResponse(content={"calendars": calendars})

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/custom-fields")
async def get_custom_fields(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get custom fields configuration."""
    ghl_service = GHLService(db)

    try:
        custom_fields = await ghl_service.get_custom_fields()
        return JSONResponse(content={"custom_fields": custom_fields})

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# AI Agent Endpoints

@router.post("/ai/nurture-sequence")
@track_request
async def create_nurture_sequence(
    lead_source: str = Body(...),
    product_info: dict[str, Any] = Body(...),
    sequence_length: int = Body(7),
    channels: list[str] = Body(["sms", "email"]),
    current_user: User = Depends(get_current_user),
):
    """Create AI-powered nurture sequence."""
    agent = GHLAutomationAgent()

    try:
        result = await agent.create_nurture_sequence(
            lead_source=lead_source,
            product_info=product_info,
            sequence_length=sequence_length,
            channels=channels,
        )

        return JSONResponse(content=result)

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/ai/optimize-pipeline")
@track_request
async def optimize_pipeline(
    pipeline_data: dict[str, Any] = Body(...),
    conversion_goals: dict[str, float] = Body(...),
    current_user: User = Depends(get_current_user),
):
    """Optimize pipeline using AI."""
    agent = GHLAutomationAgent()

    try:
        result = await agent.optimize_pipeline(
            pipeline_data=pipeline_data,
            conversion_goals=conversion_goals,
        )

        return JSONResponse(content=result)

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/ai/customer-journey")
@track_request
async def design_customer_journey(
    lifecycle_stage: str = Body(...),
    business_model: str = Body(...),
    journey_goals: list[str] = Body(...),
    current_user: User = Depends(get_current_user),
):
    """Design customer journey using AI."""
    agent = GHLAutomationAgent()

    try:
        result = await agent.design_customer_journey(
            customer_lifecycle_stage=lifecycle_stage,
            business_model=business_model,
            journey_goals=journey_goals,
        )

        return JSONResponse(content=result)

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/ai/appointment-optimization")
@track_request
async def optimize_appointments(
    appointment_type: str = Body(...),
    current_show_rate: float = Body(...),
    target_show_rate: float = Body(...),
    appointment_value: float = Body(...),
    current_user: User = Depends(get_current_user),
):
    """Optimize appointment workflow using AI."""
    agent = GHLAutomationAgent()

    try:
        result = await agent.optimize_appointment_workflow(
            appointment_type=appointment_type,
            current_show_rate=current_show_rate,
            target_show_rate=target_show_rate,
            appointment_value=appointment_value,
        )

        return JSONResponse(content=result)

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/config/location")
async def get_ghl_location_info(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get GHL location configuration."""
    return {
        "location_id": settings.GHL_LOCATION_ID,
        "api_configured": bool(settings.GHL_API_KEY),
        "webhook_url": f"{settings.API_URL}/api/v1/ghl/webhook",
    }


@router.post("/config/test")
async def test_ghl_connection(
    current_user: User = Depends(get_current_user),
):
    """Test GHL API connection."""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"https://services.leadconnectorhq.com/locations/{settings.GHL_LOCATION_ID}",
                headers={
                    "Authorization": f"Bearer {settings.GHL_API_KEY}",
                    "Content-Type": "application/json",
                    "Version": "2021-07-28",
                },
            )

            if response.status_code == 200:
                location_data = response.json()
                return {
                    "status": "connected",
                    "location": location_data.get("location", {}).get("name", "Unknown"),
                    "api_version": "v2",
                }
            else:
                return {
                    "status": "error",
                    "message": f"API returned {response.status_code}: {response.text}",
                }

    except Exception as e:
        return {
            "status": "error",
            "message": str(e),
        }
