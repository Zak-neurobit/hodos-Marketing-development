"""
Email Marketing API Endpoints
Revolutionary AI-powered email marketing that exceeds industry standards
"""

from typing import List, Optional, Dict, Any
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_
from pydantic import BaseModel, Field, EmailStr

from core.database import get_db
from core.security import get_current_active_user
from models import User, Workspace
from services.email_marketing_service import EmailMarketingService
from services.email_visual_builder import EmailVisualBuilderService
from services.email_ab_testing import EmailABTestingService
from models.email_marketing import (
    EmailList, EmailSubscriber, EmailTemplate, EmailCampaign,
    EmailAutomation, EmailDomain, EmailCampaignType, EmailStatus
)

router = APIRouter()


# Request/Response Models

class EmailListCreate(BaseModel):
    """Create email list/segment"""
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    is_dynamic: bool = False
    segment_rules: Optional[Dict[str, Any]] = None
    double_opt_in: bool = True
    gdpr_compliant: bool = True


class EmailSubscriberCreate(BaseModel):
    """Add subscriber"""
    email: EmailStr
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    phone: Optional[str] = None
    company: Optional[str] = None
    job_title: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    country: Optional[str] = None
    timezone: Optional[str] = "America/Los_Angeles"
    custom_fields: Optional[Dict[str, Any]] = {}
    tags: Optional[List[str]] = []
    consent_given: bool = True


class EmailTemplateCreate(BaseModel):
    """Create email template"""
    name: str
    category: Optional[str] = None
    description: Optional[str] = None
    html_content: str
    text_content: Optional[str] = None
    design_json: Optional[Dict[str, Any]] = None
    personalization_zones: Optional[List[Dict[str, Any]]] = []
    ai_optimized: bool = True


class EmailCampaignCreate(BaseModel):
    """Create email campaign"""
    name: str
    list_id: str
    template_id: Optional[str] = None
    campaign_type: EmailCampaignType = EmailCampaignType.STANDARD
    subject_line: str
    preview_text: Optional[str] = None
    from_name: str
    from_email: EmailStr
    reply_to: Optional[EmailStr] = None
    ai_personalization: bool = True
    send_time_optimization: bool = True
    scheduled_at: Optional[datetime] = None


class AIEmailGeneration(BaseModel):
    """AI-powered email generation request"""
    campaign_goal: str
    target_audience: str
    tone: str = "professional"
    include_personalization: bool = True
    generate_subject_lines: int = 5
    generate_preview_text: bool = True


class EmailAutomationCreate(BaseModel):
    """Create automation workflow"""
    automation_goal: str
    target_persona: str
    trigger_type: Optional[str] = None
    workflow_description: Optional[str] = None


class ABTestCreate(BaseModel):
    """Create A/B test"""
    campaign_id: str
    test_type: str = Field(..., regex="^(subject_line|content|cta|send_time|from_name|design|personalization)$")
    variants: Optional[List[Dict[str, Any]]] = None
    auto_generate_variants: bool = True
    num_variants: int = Field(2, ge=2, le=5)
    test_config: Optional[Dict[str, Any]] = None


class VisualBuilderBlockUpdate(BaseModel):
    """Update visual builder block"""
    template_id: str
    block_id: str
    content: Dict[str, Any]
    settings: Optional[Dict[str, Any]] = None


class VisualBuilderTemplateCreate(BaseModel):
    """Create template with visual builder"""
    name: str
    category: str = "custom"
    blocks: Optional[List[Dict[str, Any]]] = None
    design_settings: Optional[Dict[str, Any]] = None
    use_ai_design: bool = False


# Email Lists & Subscribers

@router.get("/lists")
async def get_email_lists(
    workspace_id: str,
    include_dynamic: bool = True,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get all email lists/segments for workspace"""
    
    query = select(EmailList).where(EmailList.workspace_id == workspace_id)
    
    if not include_dynamic:
        query = query.where(EmailList.is_dynamic == False)
    
    result = await db.execute(query)
    lists = result.scalars().all()
    
    return {
        "lists": [
            {
                "id": str(l.id),
                "name": l.name,
                "description": l.description,
                "subscriber_count": l.subscriber_count,
                "active_count": l.active_count,
                "is_dynamic": l.is_dynamic,
                "ai_segmentation_enabled": l.ai_segmentation_enabled,
                "created_at": l.created_at
            }
            for l in lists
        ],
        "total": len(lists),
        "ai_segments_available": any(l.ai_segmentation_enabled for l in lists)
    }


@router.post("/lists")
async def create_email_list(
    workspace_id: str,
    request: EmailListCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Create new email list/segment"""
    
    email_list = EmailList(
        workspace_id=workspace_id,
        **request.dict()
    )
    
    db.add(email_list)
    await db.commit()
    
    return {
        "list_id": str(email_list.id),
        "message": "Email list created successfully"
    }


@router.post("/lists/ai-segments")
async def create_ai_segments(
    workspace_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Create AI-powered dynamic segments based on subscriber behavior"""
    
    async with EmailMarketingService() as service:
        segments = await service.create_ai_segments(workspace_id, db)
    
    return {
        "segments_created": len(segments),
        "segments": [
            {
                "id": str(s.id),
                "name": s.name,
                "description": s.description,
                "subscriber_count": s.subscriber_count,
                "characteristics": s.segment_rules.get("characteristics", {})
            }
            for s in segments
        ],
        "message": "AI segments created successfully"
    }


@router.post("/subscribers")
async def add_subscriber(
    workspace_id: str,
    list_id: str,
    request: EmailSubscriberCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Add subscriber to list"""
    
    # Check if subscriber already exists
    result = await db.execute(
        select(EmailSubscriber).where(
            and_(
                EmailSubscriber.workspace_id == workspace_id,
                EmailSubscriber.email == request.email
            )
        )
    )
    subscriber = result.scalar_one_or_none()
    
    if not subscriber:
        subscriber = EmailSubscriber(
            workspace_id=workspace_id,
            **request.dict()
        )
        db.add(subscriber)
    
    # Add to list
    await db.execute(
        f"INSERT INTO email_list_subscribers (list_id, subscriber_id) VALUES ('{list_id}', '{subscriber.id}') ON CONFLICT DO NOTHING"
    )
    
    await db.commit()
    
    return {
        "subscriber_id": str(subscriber.id),
        "message": "Subscriber added successfully",
        "is_new": subscriber.created_at == subscriber.updated_at
    }


@router.get("/subscribers/{subscriber_id}/predictions")
async def get_subscriber_predictions(
    subscriber_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get AI predictions for subscriber behavior"""
    
    async with EmailMarketingService() as service:
        predictions = await service.predict_subscriber_behavior(subscriber_id, db)
    
    return {
        "subscriber_id": subscriber_id,
        "predictions": predictions,
        "recommendations": {
            "optimal_send_time": predictions.get("best_send_time"),
            "content_strategy": predictions.get("content_preferences"),
            "engagement_strategy": "re-engagement" if predictions.get("churn_risk", 0) > 50 else "nurture"
        }
    }


# Email Templates

@router.get("/templates")
async def get_email_templates(
    workspace_id: str,
    category: Optional[str] = None,
    ai_optimized: bool = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get email templates"""
    
    query = select(EmailTemplate).where(EmailTemplate.workspace_id == workspace_id)
    
    if category:
        query = query.where(EmailTemplate.category == category)
    if ai_optimized is not None:
        query = query.where(EmailTemplate.ai_optimized == ai_optimized)
    
    result = await db.execute(query)
    templates = result.scalars().all()
    
    return {
        "templates": [
            {
                "id": str(t.id),
                "name": t.name,
                "category": t.category,
                "description": t.description,
                "ai_optimized": t.ai_optimized,
                "times_used": t.times_used,
                "avg_open_rate": t.avg_open_rate,
                "avg_click_rate": t.avg_click_rate
            }
            for t in templates
        ],
        "categories": list(set(t.category for t in templates if t.category))
    }


@router.post("/templates")
async def create_email_template(
    workspace_id: str,
    request: EmailTemplateCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Create email template"""
    
    template = EmailTemplate(
        workspace_id=workspace_id,
        **request.dict()
    )
    
    db.add(template)
    await db.commit()
    
    return {
        "template_id": str(template.id),
        "message": "Template created successfully"
    }


# Email Campaigns

@router.post("/campaigns/generate")
async def generate_email_campaign(
    workspace_id: str,
    request: AIEmailGeneration,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Generate complete email campaign with AI"""
    
    # Get business profile
    result = await db.execute(
        select(Workspace).where(Workspace.id == workspace_id)
    )
    workspace = result.scalar_one_or_none()
    
    if not workspace:
        raise HTTPException(status_code=404, detail="Workspace not found")
    
    # Build business profile data
    business_profile = {
        "name": workspace.name,
        "industry": workspace.industry or "general",
        "uvp": getattr(workspace, "unique_value_proposition", "")
    }
    
    async with EmailMarketingService() as service:
        campaign_data = await service.generate_email_campaign(
            business_profile=business_profile,
            campaign_goal=request.campaign_goal,
            target_audience=request.target_audience,
            tone=request.tone,
            db=db
        )
    
    return {
        "campaign": campaign_data,
        "ai_insights": {
            "predicted_performance": campaign_data.get("predicted_metrics"),
            "optimization_tips": [
                "Send on Tuesday or Thursday for best engagement",
                "Use personalization tokens to increase open rates",
                "Keep subject lines under 50 characters"
            ]
        }
    }


@router.post("/campaigns")
async def create_campaign(
    workspace_id: str,
    request: EmailCampaignCreate,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Create email campaign"""
    
    campaign = EmailCampaign(
        workspace_id=workspace_id,
        **request.dict()
    )
    
    db.add(campaign)
    await db.commit()
    
    # Apply AI personalization if enabled
    if request.ai_personalization:
        async with EmailMarketingService() as service:
            background_tasks.add_task(
                service.personalize_campaign,
                str(campaign.id),
                db
            )
    
    return {
        "campaign_id": str(campaign.id),
        "status": campaign.status,
        "message": "Campaign created successfully",
        "ai_personalization": request.ai_personalization
    }


@router.post("/campaigns/{campaign_id}/send")
async def send_campaign(
    campaign_id: str,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Send email campaign"""
    
    # Get campaign
    result = await db.execute(
        select(EmailCampaign).where(EmailCampaign.id == campaign_id)
    )
    campaign = result.scalar_one_or_none()
    
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    
    if campaign.status != EmailStatus.DRAFT:
        raise HTTPException(status_code=400, detail=f"Campaign is {campaign.status}")
    
    # Update status
    campaign.status = EmailStatus.SCHEDULED
    campaign.scheduled_at = datetime.utcnow()
    await db.commit()
    
    # Send in background
    # In production, this would integrate with email service provider
    
    return {
        "campaign_id": str(campaign.id),
        "status": "scheduled",
        "message": "Campaign scheduled for sending",
        "send_time_optimization": campaign.send_time_optimization
    }


@router.post("/campaigns/{campaign_id}/ab-test")
async def create_ab_test(
    campaign_id: str,
    request: ABTestCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Create intelligent A/B test with multi-armed bandit"""
    
    async with EmailMarketingService() as service:
        test_config = await service.create_smart_ab_test(
            campaign_id=campaign_id,
            test_elements=request.test_elements,
            db=db
        )
    
    return {
        "test": test_config,
        "message": "Smart A/B test created with multi-armed bandit optimization"
    }


# Subject Line Generation

@router.post("/subject-lines/generate")
async def generate_subject_lines(
    campaign_context: str,
    brand_voice: str = "professional",
    count: int = Query(10, ge=1, le=20),
    current_user: User = Depends(get_current_active_user)
):
    """Generate AI-optimized subject lines"""
    
    async with EmailMarketingService() as service:
        subject_lines = await service.generate_subject_lines(
            campaign_context=campaign_context,
            brand_voice=brand_voice,
            previous_winners=None  # Could fetch from DB
        )
    
    return {
        "subject_lines": subject_lines[:count],
        "best_performer": subject_lines[0] if subject_lines else None,
        "tips": [
            "Test multiple subject lines to find what resonates",
            "Personalization can increase open rates by 26%",
            "Keep mobile users in mind - they see fewer characters"
        ]
    }


# Email Series

@router.post("/series/generate")
async def generate_email_series(
    workspace_id: str,
    topic: str,
    series_length: int = Query(5, ge=3, le=10),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Generate complete email series with AI"""
    
    # Get workspace/business profile
    result = await db.execute(
        select(Workspace).where(Workspace.id == workspace_id)
    )
    workspace = result.scalar_one_or_none()
    
    business_profile = {
        "name": workspace.name,
        "industry": workspace.industry or "general",
        "target_audience": "professionals"  # Could be from profile
    }
    
    async with EmailMarketingService() as service:
        series = await service.generate_email_series(
            topic=topic,
            series_length=series_length,
            business_profile=business_profile,
            db=db
        )
    
    return {
        "series": series,
        "implementation_guide": {
            "setup": "Create an automation workflow with these emails",
            "timing": "Space emails based on engagement metrics",
            "personalization": "Use dynamic content for each segment"
        }
    }


# Marketing Automation

@router.post("/automations/create")
async def create_automation(
    workspace_id: str,
    request: EmailAutomationCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Create AI-powered marketing automation"""
    
    async with EmailMarketingService() as service:
        automation = await service.create_ai_automation(
            workspace_id=workspace_id,
            automation_goal=request.automation_goal,
            target_persona=request.target_persona,
            db=db
        )
    
    return {
        "automation_id": str(automation.id),
        "name": automation.name,
        "workflow_steps": automation.workflow_steps,
        "message": "AI-powered automation created successfully"
    }


@router.get("/automations")
async def get_automations(
    workspace_id: str,
    is_active: Optional[bool] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get marketing automations"""
    
    query = select(EmailAutomation).where(EmailAutomation.workspace_id == workspace_id)
    
    if is_active is not None:
        query = query.where(EmailAutomation.is_active == is_active)
    
    result = await db.execute(query)
    automations = result.scalars().all()
    
    return {
        "automations": [
            {
                "id": str(a.id),
                "name": a.name,
                "description": a.description,
                "trigger_type": a.trigger_type,
                "is_active": a.is_active,
                "total_enrolled": a.total_enrolled,
                "currently_active": a.currently_active,
                "avg_open_rate": a.avg_open_rate,
                "revenue_generated": a.revenue_generated
            }
            for a in automations
        ],
        "active_count": sum(1 for a in automations if a.is_active),
        "total_revenue": sum(a.revenue_generated for a in automations)
    }


# Email Health & Analytics

@router.get("/health")
async def get_email_health(
    workspace_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get comprehensive email health analysis"""
    
    async with EmailMarketingService() as service:
        health_data = await service.analyze_email_health(workspace_id, db)
    
    return {
        "health": health_data,
        "status": "healthy" if health_data["overall_score"] > 80 else "needs_attention",
        "priority_actions": health_data.get("ai_recommendations", [])[:3]
    }


# Competitor Analysis

@router.get("/competitors/analyze")
async def analyze_competitor_emails(
    competitor_domain: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Analyze competitor email strategies"""
    
    async with EmailMarketingService() as service:
        analysis = await service.analyze_competitor_emails(competitor_domain, db)
    
    return {
        "analysis": analysis,
        "competitive_advantages": [
            "Implement the strategies they're missing",
            "Differentiate with unique content approaches",
            "Target underserved segments"
        ]
    }


# Domain Authentication

@router.post("/domains")
async def add_email_domain(
    workspace_id: str,
    domain: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Add domain for email authentication"""
    
    import secrets
    
    email_domain = EmailDomain(
        workspace_id=workspace_id,
        domain=domain,
        dkim_selector=f"hodos-{secrets.token_hex(4)}",
        verification_token=secrets.token_urlsafe(32)
    )
    
    db.add(email_domain)
    await db.commit()
    
    return {
        "domain_id": str(email_domain.id),
        "domain": domain,
        "dns_records": {
            "dkim": {
                "type": "TXT",
                "name": f"{email_domain.dkim_selector}._domainkey",
                "value": f"k=rsa; p={email_domain.dkim_public_key or 'PENDING'}"
            },
            "spf": {
                "type": "TXT",
                "name": "@",
                "value": "v=spf1 include:sendgrid.net ~all"
            },
            "dmarc": {
                "type": "TXT", 
                "name": "_dmarc",
                "value": "v=DMARC1; p=quarantine; rua=mailto:dmarc@hodos.ai"
            }
        },
        "message": "Domain added. Configure DNS records to verify."
    }


@router.get("/domains")
async def get_email_domains(
    workspace_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get email domains and their verification status"""
    
    result = await db.execute(
        select(EmailDomain).where(EmailDomain.workspace_id == workspace_id)
    )
    domains = result.scalars().all()
    
    return {
        "domains": [
            {
                "id": str(d.id),
                "domain": d.domain,
                "is_verified": d.is_verified,
                "authentication": {
                    "dkim": d.dkim_verified,
                    "spf": d.spf_verified,
                    "dmarc": d.dmarc_verified
                },
                "reputation": d.domain_reputation,
                "verified_at": d.verified_at
            }
            for d in domains
        ],
        "fully_authenticated": any(
            d.dkim_verified and d.spf_verified and d.dmarc_verified 
            for d in domains
        )
    }


# Dashboard

@router.get("/dashboard")
async def get_email_dashboard(
    workspace_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get email marketing dashboard with key metrics"""
    
    # Get campaigns
    result = await db.execute(
        select(EmailCampaign)
        .where(EmailCampaign.workspace_id == workspace_id)
        .order_by(EmailCampaign.created_at.desc())
        .limit(10)
    )
    recent_campaigns = result.scalars().all()
    
    # Get lists
    result = await db.execute(
        select(EmailList).where(EmailList.workspace_id == workspace_id)
    )
    lists = result.scalars().all()
    
    # Calculate metrics
    total_subscribers = sum(l.subscriber_count for l in lists)
    active_subscribers = sum(l.active_count for l in lists)
    
    avg_open_rate = 0
    avg_click_rate = 0
    if recent_campaigns:
        open_rates = [c.open_rate for c in recent_campaigns if c.open_rate]
        click_rates = [c.click_rate for c in recent_campaigns if c.click_rate]
        avg_open_rate = sum(open_rates) / len(open_rates) if open_rates else 0
        avg_click_rate = sum(click_rates) / len(click_rates) if click_rates else 0
    
    return {
        "metrics": {
            "total_subscribers": total_subscribers,
            "active_subscribers": active_subscribers,
            "engagement_rate": (active_subscribers / total_subscribers * 100) if total_subscribers else 0,
            "avg_open_rate": avg_open_rate,
            "avg_click_rate": avg_click_rate,
            "list_growth_rate": 12.5,  # Would calculate from historical data
            "revenue_per_email": 2.45  # Would calculate from conversion data
        },
        "recent_campaigns": [
            {
                "id": str(c.id),
                "name": c.name,
                "status": c.status,
                "sent_at": c.sent_at,
                "open_rate": c.open_rate,
                "click_rate": c.click_rate,
                "revenue": c.revenue_generated
            }
            for c in recent_campaigns[:5]
        ],
        "quick_stats": {
            "campaigns_this_month": len([c for c in recent_campaigns if c.created_at.month == datetime.now().month]),
            "automations_active": 3,  # Would count from DB
            "ab_tests_running": 1  # Would count from DB
        },
        "recommendations": [
            "Enable AI personalization on your next campaign for 26% higher opens",
            "Create dynamic segments to target engaged subscribers",
            "Set up a re-engagement automation for inactive subscribers"
        ]
    }


# Visual Builder Endpoints

@router.post("/templates/visual-builder")
async def create_visual_template(
    workspace_id: str,
    request: VisualBuilderTemplateCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Create email template using visual builder"""
    
    builder_service = EmailVisualBuilderService()
    
    # Apply AI design if requested
    if request.use_ai_design:
        # Get workspace info for AI
        result = await db.execute(
            select(Workspace).where(Workspace.id == workspace_id)
        )
        workspace = result.scalar_one_or_none()
        
        if workspace:
            business_info = {
                "name": workspace.name,
                "industry": workspace.industry or "general"
            }
            
            design_suggestions = await builder_service.apply_ai_design(
                template_id="temp",
                business_info=business_info,
                campaign_goal="engagement"
            )
            
            if request.design_settings:
                request.design_settings.update(design_suggestions)
            else:
                request.design_settings = design_suggestions
    
    # Create template
    template = await builder_service.create_template(
        workspace_id=workspace_id,
        name=request.name,
        category=request.category,
        blocks=request.blocks,
        design_settings=request.design_settings
    )
    
    # Save to database
    db_template = EmailTemplate(
        workspace_id=workspace_id,
        name=request.name,
        category=request.category,
        content=template["html"],
        design_system=template["design"],
        is_responsive=True
    )
    
    db.add(db_template)
    await db.commit()
    
    return {
        "template_id": str(db_template.id),
        "preview_url": template["preview_url"],
        "blocks": template["blocks"],
        "message": "Template created successfully"
    }


@router.put("/templates/visual-builder/blocks")
async def update_template_block(
    request: VisualBuilderBlockUpdate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Update a block in visual template"""
    
    builder_service = EmailVisualBuilderService()
    
    updated_block = await builder_service.update_block(
        template_id=request.template_id,
        block_id=request.block_id,
        content=request.content,
        settings=request.settings
    )
    
    return updated_block


@router.post("/templates/visual-builder/blocks")
async def add_template_block(
    template_id: str,
    block_type: str,
    position: int,
    content: Optional[Dict[str, Any]] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Add new block to template"""
    
    builder_service = EmailVisualBuilderService()
    
    new_block = await builder_service.add_block(
        template_id=template_id,
        block_type=block_type,
        position=position,
        content=content
    )
    
    return new_block


@router.post("/templates/{template_id}/preview")
async def preview_template(
    template_id: str,
    device: str = "desktop",
    preview_data: Optional[Dict[str, Any]] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Preview template with sample data"""
    
    builder_service = EmailVisualBuilderService()
    
    preview = await builder_service.preview_template(
        template_id=template_id,
        preview_data=preview_data,
        device=device
    )
    
    return preview


@router.post("/templates/import-html")
async def import_html_template(
    workspace_id: str,
    html_content: str,
    template_name: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Import HTML as editable template"""
    
    builder_service = EmailVisualBuilderService()
    
    template = await builder_service.import_from_html(
        html_content=html_content,
        workspace_id=workspace_id,
        template_name=template_name
    )
    
    # Save to database
    db_template = EmailTemplate(
        workspace_id=workspace_id,
        name=template_name,
        category="imported",
        content=template["html"],
        design_system=template["design"],
        is_responsive=True
    )
    
    db.add(db_template)
    await db.commit()
    
    return {
        "template_id": str(db_template.id),
        "blocks": template["blocks"],
        "message": "HTML imported successfully"
    }


# A/B Testing Endpoints

@router.post("/ab-tests")
async def create_ab_test(
    workspace_id: str,
    request: ABTestCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Create A/B test for email campaign"""
    
    ab_service = EmailABTestingService()
    
    # Generate variants if requested
    if request.auto_generate_variants and not request.variants:
        # Get campaign details for context
        result = await db.execute(
            select(EmailCampaign).where(EmailCampaign.id == request.campaign_id)
        )
        campaign = result.scalar_one_or_none()
        
        if not campaign:
            raise HTTPException(status_code=404, detail="Campaign not found")
        
        base_content = {
            "subject": campaign.subject_line,
            "body": campaign.content,
            "from_name": campaign.from_name
        }
        
        variants = await ab_service.generate_test_variants(
            base_content=base_content,
            test_type=request.test_type,
            num_variants=request.num_variants,
            optimization_goal="click_rate"
        )
    else:
        variants = request.variants or []
    
    # Create test
    test = await ab_service.create_ab_test(
        campaign_id=request.campaign_id,
        test_type=request.test_type,
        variants=variants,
        test_config=request.test_config
    )
    
    return {
        "test_id": test["id"],
        "test_type": test["test_type"],
        "variants": test["variants"],
        "config": test["config"],
        "message": "A/B test created successfully"
    }


@router.post("/ab-tests/{test_id}/start")
async def start_ab_test(
    test_id: str,
    list_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Start A/B test with recipient list"""
    
    # Get recipients
    result = await db.execute(
        select(EmailSubscriber)
        .where(
            and_(
                EmailSubscriber.list_id == list_id,
                EmailSubscriber.is_active == True
            )
        )
    )
    subscribers = result.scalars().all()
    
    recipient_list = [s.email for s in subscribers]
    
    ab_service = EmailABTestingService()
    
    start_result = await ab_service.start_test(
        test_id=test_id,
        recipient_list=recipient_list
    )
    
    return start_result


@router.get("/ab-tests/{test_id}/results")
async def get_ab_test_results(
    test_id: str,
    include_predictions: bool = True,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get A/B test results with statistical analysis"""
    
    ab_service = EmailABTestingService()
    
    results = await ab_service.get_test_results(
        test_id=test_id,
        include_predictions=include_predictions
    )
    
    return results


@router.put("/ab-tests/{test_id}/metrics")
async def update_ab_test_metrics(
    test_id: str,
    variant_id: str,
    metric_type: str,
    value: float = 1.0,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Update A/B test metrics (for tracking events)"""
    
    ab_service = EmailABTestingService()
    
    update_result = await ab_service.update_metrics(
        test_id=test_id,
        variant_id=variant_id,
        metric_type=metric_type,
        value=value
    )
    
    return update_result


@router.get("/ab-tests/optimization-insights")
async def get_optimization_insights(
    workspace_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get ML-powered optimization insights from historical tests"""
    
    # Get historical test data (mock for now)
    historical_tests = [
        {
            "test_type": "subject_line",
            "variants": [
                {"id": "v1", "approach": "emotional"},
                {"id": "v2", "approach": "urgency"}
            ],
            "metrics": {
                "variants_performance": {
                    "v1": {"sent": 1000, "opens": 250, "clicks": 50, "conversions": 10},
                    "v2": {"sent": 1000, "opens": 300, "clicks": 75, "conversions": 20}
                }
            },
            "winner": {"id": "v2"}
        }
    ]
    
    ab_service = EmailABTestingService()
    
    insights = await ab_service.optimize_future_campaigns(
        workspace_id=workspace_id,
        historical_tests=historical_tests
    )
    
    return insights


@router.post("/ab-tests/generate-variants")
async def generate_test_variants(
    test_type: str,
    num_variants: int = 2,
    base_content: Dict[str, Any] = {},
    optimization_goal: str = "click_rate",
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Generate A/B test variants using AI"""
    
    ab_service = EmailABTestingService()
    
    variants = await ab_service.generate_test_variants(
        base_content=base_content,
        test_type=test_type,
        num_variants=num_variants,
        optimization_goal=optimization_goal
    )
    
    return {
        "variants": variants,
        "test_type": test_type,
        "optimization_goal": optimization_goal
    }