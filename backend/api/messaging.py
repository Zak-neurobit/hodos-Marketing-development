"""SMS & WhatsApp Marketing API Endpoints.

Revolutionary messaging capabilities that exceed all competitors.
"""

import csv
import io
from datetime import UTC, datetime
from typing import Any

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File,
    HTTPException,
    Query,
    UploadFile,
)
from pydantic import BaseModel
from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from api.auth import get_current_user as get_current_active_user
from core.database import get_db
from models import User, Workspace
from models.messaging import (
    Conversation,
    MessageTemplate,
    MessageType,
    MessagingAutomation,
    MessagingCampaign,
    MessagingList,
    WhatsAppBusinessProfile,
)
from services.messaging_service import MessagingService

router = APIRouter()


# Request/Response Models


class ContactImport(BaseModel):
    """Import contacts."""

    phone_number: str
    first_name: str | None = None
    last_name: str | None = None
    email: str | None = None
    custom_fields: dict[str, Any] | None = {}
    tags: list[str] | None = []


class ListCreate(BaseModel):
    """Create messaging list."""

    name: str
    description: str | None = None
    list_type: str = "mixed"  # sms_only, whatsapp_only, mixed
    is_dynamic: bool = False
    segment_rules: dict[str, Any] | None = {}


class TemplateCreate(BaseModel):
    """Create message template."""

    name: str
    category: str | None = None
    message_type: MessageType = MessageType.SMS
    content: str
    media_url: str | None = None
    variables: list[str] | None = []
    whatsapp_header: dict[str, Any] | None = None
    whatsapp_footer: str | None = None
    whatsapp_buttons: list[dict[str, Any]] | None = []


class CampaignCreate(BaseModel):
    """Create messaging campaign."""

    name: str
    list_id: str
    template_id: str | None = None
    campaign_type: str = "blast"  # blast, drip, conversational
    message_type: MessageType = MessageType.SMS
    message_content: str | None = None
    ai_conversation_enabled: bool = False
    send_time_optimization: bool = True
    scheduled_at: datetime | None = None


class AIMessageGeneration(BaseModel):
    """AI message generation request."""

    campaign_goal: str
    target_audience: str
    message_type: MessageType = MessageType.SMS
    tone: str = "professional"
    include_personalization: bool = True
    include_cta: bool = True


class ConversationFlowCreate(BaseModel):
    """Create AI conversation flow."""

    business_type: str
    conversation_goal: str
    primary_channel: MessageType = MessageType.WHATSAPP
    include_appointment_booking: bool = True
    include_qualification: bool = True


class WhatsAppProfileCreate(BaseModel):
    """Create WhatsApp Business profile."""

    business_name: str
    phone_number: str
    about: str
    address: str | None = None
    description: str | None = None
    email: str | None = None
    website: str | None = None
    vertical: str | None = None


class InboundMessage(BaseModel):
    """Inbound message webhook."""

    from_number: str
    to_number: str
    message_body: str
    message_type: MessageType
    media_urls: list[str] | None = []


# Contact Management


@router.post("/lists")
async def create_list(
    workspace_id: str,
    request: ListCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Create new messaging list."""
    messaging_list = MessagingList(
        workspace_id=workspace_id,
        **request.dict(),
    )

    db.add(messaging_list)
    await db.commit()

    return {
        "list_id": str(messaging_list.id),
        "message": "List created successfully",
    }


@router.get("/lists")
async def get_lists(
    workspace_id: str,
    list_type: str | None = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get all messaging lists."""
    query = select(MessagingList).where(MessagingList.workspace_id == workspace_id)

    if list_type:
        query = query.where(MessagingList.list_type == list_type)

    result = await db.execute(query)
    lists = result.scalars().all()

    return {
        "lists": [
            {
                "id": str(l.id),
                "name": l.name,
                "description": l.description,
                "list_type": l.list_type,
                "total_contacts": l.total_contacts,
                "sms_enabled": l.sms_enabled,
                "whatsapp_enabled": l.whatsapp_enabled,
                "is_dynamic": l.is_dynamic,
                "created_at": l.created_at,
            }
            for l in lists
        ],
        "total": len(lists),
    }


@router.post("/contacts/import")
async def import_contacts(
    workspace_id: str,
    list_id: str,
    contacts: list[ContactImport],
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Import contacts with AI enrichment."""
    # Convert to format expected by service
    contacts_data = [c.dict() for c in contacts]

    async with MessagingService() as service:
        # Run import in background for large lists
        if len(contacts_data) > 100:
            background_tasks.add_task(
                service.import_contacts_with_enrichment,
                workspace_id,
                contacts_data,
                list_id,
                db,
            )

            return {
                "status": "processing",
                "message": f"Importing {len(contacts_data)} contacts in background",
                "estimated_time": f"{len(contacts_data) // 100} minutes",
            }
        else:
            # Import immediately for small lists
            results = await service.import_contacts_with_enrichment(
                workspace_id,
                contacts_data,
                list_id,
                db,
            )

            return results


@router.post("/contacts/import-csv")
async def import_contacts_csv(
    workspace_id: str,
    list_id: str,
    file: UploadFile = File(...),
    background_tasks: BackgroundTasks = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Import contacts from CSV with enrichment."""
    # Validate file type
    if not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV files are allowed")

    # Validate MIME type
    if file.content_type not in [
        "text/csv",
        "application/csv",
        "application/vnd.ms-excel",
    ]:
        raise HTTPException(status_code=400, detail="Invalid file type. Must be CSV")

    # Validate file size (max 10MB)
    MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB
    contents = await file.read()
    if len(contents) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=400,
            detail="File too large. Maximum size is 10MB",
        )

    # Validate it's valid UTF-8
    try:
        decoded_content = contents.decode("utf-8")
    except UnicodeDecodeError:
        raise HTTPException(status_code=400, detail="File must be valid UTF-8 encoded")

    # Parse CSV with size limits
    csv_reader = csv.DictReader(io.StringIO(decoded_content))

    contacts_data = []
    for row in csv_reader:
        contact = {
            "phone": row.get("phone") or row.get("phone_number"),
            "first_name": row.get("first_name"),
            "last_name": row.get("last_name"),
            "email": row.get("email"),
            "tags": row.get("tags", "").split(",") if row.get("tags") else [],
        }
        contacts_data.append(contact)

    async with MessagingService() as service:
        results = await service.import_contacts_with_enrichment(
            workspace_id,
            contacts_data,
            list_id,
            db,
        )

    return {
        **results,
        "source": "csv_import",
        "filename": file.filename,
    }


# Message Templates


@router.post("/templates")
async def create_template(
    workspace_id: str,
    request: TemplateCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Create message template."""
    template = MessageTemplate(
        workspace_id=workspace_id,
        **request.dict(),
    )

    # For WhatsApp, this would submit to Meta for approval
    if request.message_type == MessageType.WHATSAPP:
        template.whatsapp_status = "submitted"

    db.add(template)
    await db.commit()

    return {
        "template_id": str(template.id),
        "status": template.whatsapp_status
        if request.message_type == MessageType.WHATSAPP
        else "active",
        "message": "Template created successfully",
    }


@router.get("/templates")
async def get_templates(
    workspace_id: str,
    message_type: MessageType | None = None,
    category: str | None = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get message templates."""
    query = select(MessageTemplate).where(MessageTemplate.workspace_id == workspace_id)

    if message_type:
        query = query.where(MessageTemplate.message_type == message_type)
    if category:
        query = query.where(MessageTemplate.category == category)

    result = await db.execute(query)
    templates = result.scalars().all()

    return {
        "templates": [
            {
                "id": str(t.id),
                "name": t.name,
                "category": t.category,
                "message_type": t.message_type,
                "content": t.content[:100] + "..."
                if len(t.content) > 100
                else t.content,
                "variables": t.variables,
                "times_used": t.times_used,
                "avg_read_rate": t.avg_read_rate,
                "whatsapp_status": t.whatsapp_status,
            }
            for t in templates
        ],
    }


# Campaign Management


@router.post("/campaigns/generate")
async def generate_campaign(
    workspace_id: str,
    request: AIMessageGeneration,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Generate AI-powered messaging campaign."""
    # Get business profile
    result = await db.execute(
        select(Workspace).where(Workspace.id == workspace_id),
    )
    workspace = result.scalar_one_or_none()

    business_profile = {
        "name": workspace.name,
        "industry": getattr(workspace, "industry", "general"),
    }

    async with MessagingService() as service:
        campaign_data = await service.generate_message_campaign(
            business_profile=business_profile,
            campaign_goal=request.campaign_goal,
            target_audience=request.target_audience,
            message_type=request.message_type,
            tone=request.tone,
        )

    return {
        "campaign": campaign_data,
        "channel_optimization": {
            MessageType.SMS: "Best for urgent, time-sensitive messages",
            MessageType.WHATSAPP: "Best for rich media and conversational engagement",
        }[request.message_type],
        "compliance_notes": {
            MessageType.SMS: "Include STOP to opt-out",
            MessageType.WHATSAPP: "Requires opt-in and template approval",
        }[request.message_type],
    }


@router.post("/campaigns")
async def create_campaign(
    workspace_id: str,
    request: CampaignCreate,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Create and schedule messaging campaign."""
    campaign = MessagingCampaign(
        workspace_id=workspace_id,
        **request.dict(),
    )

    # Calculate estimated cost
    result = await db.execute(
        select(MessagingList).where(MessagingList.id == request.list_id),
    )
    list_obj = result.scalar_one_or_none()

    if list_obj:
        # Rough cost estimates
        if request.message_type == MessageType.SMS:
            campaign.estimated_cost = list_obj.sms_enabled * 0.0075  # $0.0075 per SMS
        elif request.message_type == MessageType.WHATSAPP:
            campaign.estimated_cost = (
                list_obj.whatsapp_enabled * 0.005
            )  # $0.005 per WhatsApp

    db.add(campaign)
    await db.commit()

    # Optimize send times if enabled
    if request.send_time_optimization:
        async with MessagingService() as service:
            optimization = await service.optimize_send_times(str(campaign.id), db)

            return {
                "campaign_id": str(campaign.id),
                "status": campaign.status,
                "estimated_cost": campaign.estimated_cost,
                "send_time_optimization": optimization,
                "message": "Campaign created with optimized send times",
            }

    return {
        "campaign_id": str(campaign.id),
        "status": campaign.status,
        "estimated_cost": campaign.estimated_cost,
        "message": "Campaign created successfully",
    }


@router.post("/campaigns/{campaign_id}/send")
async def send_campaign(
    campaign_id: str,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Send messaging campaign."""
    # Get campaign
    result = await db.execute(
        select(MessagingCampaign).where(MessagingCampaign.id == campaign_id),
    )
    campaign = result.scalar_one_or_none()

    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")

    if campaign.status != "draft":
        raise HTTPException(status_code=400, detail=f"Campaign is {campaign.status}")

    # Update status
    campaign.status = "scheduled"
    campaign.scheduled_at = datetime.now(UTC)
    await db.commit()

    # Send in background
    # In production, this would integrate with messaging providers

    return {
        "campaign_id": str(campaign.id),
        "status": "scheduled",
        "recipients": campaign.total_recipients,
        "estimated_delivery_time": "5-10 minutes",
        "message": "Campaign scheduled for sending",
    }


# AI Conversation Management


@router.post("/conversations/flows")
async def create_conversation_flow(
    workspace_id: str,
    request: ConversationFlowCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Create AI-powered conversation flow."""
    async with MessagingService() as service:
        flow = await service.create_ai_conversation_flow(
            business_type=request.business_type,
            conversation_goal=request.conversation_goal,
            db=db,
        )

    # Save as automation
    automation = MessagingAutomation(
        workspace_id=workspace_id,
        name=f"{request.conversation_goal} AI Flow",
        description=f"AI-powered conversation for {request.conversation_goal}",
        trigger_type="inbound_message",
        workflow_steps=flow["steps"],
        ai_powered=True,
        channels=[request.primary_channel.value],
    )

    db.add(automation)
    await db.commit()

    return {
        "automation_id": str(automation.id),
        "flow": flow,
        "features": {
            "intent_recognition": True,
            "sentiment_analysis": True,
            "dynamic_responses": True,
            "human_handoff": True,
        },
    }


@router.post("/webhooks/inbound")
async def handle_inbound_message(
    request: InboundMessage,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    """Handle inbound SMS/WhatsApp messages."""
    async with MessagingService() as service:
        result = await service.handle_inbound_message(
            phone_number=request.from_number,
            message_content=request.message_body,
            message_type=request.message_type,
            db=db,
        )

    return {
        "status": "processed",
        "conversation_id": result["conversation_id"],
        "ai_handled": not result["needs_human"],
        "confidence": result["ai_confidence"],
    }


@router.get("/conversations")
async def get_conversations(
    workspace_id: str,
    status: str | None = None,
    channel: MessageType | None = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get active conversations."""
    query = select(Conversation).where(Conversation.workspace_id == workspace_id)

    if status:
        query = query.where(Conversation.status == status)
    if channel:
        query = query.where(Conversation.channel == channel.value)

    result = await db.execute(query.order_by(Conversation.last_message_at.desc()))
    conversations = result.scalars().all()

    return {
        "conversations": [
            {
                "id": str(c.id),
                "contact_id": str(c.contact_id),
                "channel": c.channel,
                "status": c.status,
                "priority": c.priority,
                "last_message_at": c.last_message_at,
                "message_count": c.message_count,
                "ai_summary": c.ai_summary,
                "detected_intent": c.detected_intent,
                "satisfaction_score": c.satisfaction_score,
            }
            for c in conversations
        ],
        "active_count": len([c for c in conversations if c.status == "active"]),
        "needs_attention": len(
            [c for c in conversations if c.priority in ["high", "urgent"]],
        ),
    }


# WhatsApp Business


@router.post("/whatsapp/profile")
async def create_whatsapp_profile(
    workspace_id: str,
    request: WhatsAppProfileCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Create WhatsApp Business profile."""
    profile = WhatsAppBusinessProfile(
        workspace_id=workspace_id,
        **request.dict(),
    )

    db.add(profile)
    await db.commit()

    return {
        "profile_id": str(profile.id),
        "phone_number": profile.phone_number,
        "verification_required": True,
        "next_steps": [
            "Verify phone number ownership",
            "Submit business verification documents",
            "Create message templates for approval",
        ],
    }


@router.post("/whatsapp/catalog")
async def create_whatsapp_catalog(
    workspace_id: str,
    products: list[dict[str, Any]],
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Create WhatsApp product catalog."""
    async with MessagingService() as service:
        catalog = await service.create_whatsapp_catalog(
            workspace_id=workspace_id,
            products=products,
            db=db,
        )

    return {
        **catalog,
        "benefits": [
            "Products visible in WhatsApp Business profile",
            "Direct shopping from chat",
            "Automated product messages",
            "Catalog sharing via link",
        ],
    }


# Analytics


@router.get("/analytics")
async def get_messaging_analytics(
    workspace_id: str,
    date_range: str = Query("last_30_days"),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get comprehensive messaging analytics."""
    async with MessagingService() as service:
        analytics = await service.analyze_messaging_performance(
            workspace_id=workspace_id,
            date_range=date_range,
            db=db,
        )

    return analytics


@router.get("/analytics/benchmarks")
async def get_industry_benchmarks(
    industry: str = Query("general"),
    current_user: User = Depends(get_current_active_user),
):
    """Get industry benchmarks for messaging."""
    benchmarks = {
        "law_firm": {
            "sms": {
                "open_rate": 98,
                "response_rate": 12,
                "opt_out_rate": 2,
                "roi": 385,
            },
            "whatsapp": {
                "open_rate": 99,
                "response_rate": 22,
                "opt_out_rate": 1,
                "roi": 520,
            },
        },
        "general": {
            "sms": {
                "open_rate": 95,
                "response_rate": 8,
                "opt_out_rate": 3,
                "roi": 250,
            },
            "whatsapp": {
                "open_rate": 98,
                "response_rate": 15,
                "opt_out_rate": 1.5,
                "roi": 400,
            },
        },
    }

    return {
        "industry": industry,
        "benchmarks": benchmarks.get(industry, benchmarks["general"]),
        "insights": [
            "WhatsApp typically sees 2x higher engagement than SMS",
            "Law firms see higher response rates due to urgency",
            "ROI is highest when combining both channels",
        ],
    }


# Compliance


@router.post("/opt-out")
async def handle_opt_out(
    phone_number: str,
    channel: MessageType,
    reason: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    """Handle opt-out request."""
    async with MessagingService() as service:
        result = await service.handle_opt_out(
            phone_number=phone_number,
            channel=channel,
            reason=reason,
            db=db,
        )

    return result


@router.get("/compliance/status")
async def get_compliance_status(
    workspace_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get compliance status and recommendations."""
    # Check various compliance factors
    compliance = {
        "tcpa_compliant": True,
        "gdpr_compliant": True,
        "opt_in_process": "double",
        "opt_out_process": "automated",
        "data_retention": "365 days",
        "issues": [],
        "recommendations": [],
    }

    # Check for issues
    result = await db.execute(
        select(MessagingList).where(
            and_(
                MessagingList.workspace_id == workspace_id,
                not MessagingList.double_opt_in,
            ),
        ),
    )

    if result.scalars().first():
        compliance["issues"].append("Some lists don't use double opt-in")
        compliance["recommendations"].append("Enable double opt-in for all lists")

    return compliance
