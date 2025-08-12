"""GoHighLevel API Endpoints

This module provides REST API endpoints for GoHighLevel integration:
- Contact management and syncing
- Campaign and workflow automation
- Pipeline and opportunity management
- Appointment scheduling
- SMS and email orchestration
"""

from typing import List, Optional, Dict, Any
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query, Body
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from ....core.database import get_db
from ....core.security import get_current_user
from ....core.monitoring import track_request
from ....models.user import User
from ....services.gohighlevel_service import GoHighLevelService
from ....agents.ghl_automation_agent import GHLAutomationAgent
from ....schemas.gohighlevel import (
    GHLContactCreate, GHLContactSync, GHLContactResponse,
    GHLCampaignCreate, GHLCampaignResponse,
    GHLOpportunityCreate, GHLOpportunityUpdate, GHLOpportunityResponse,
    GHLAppointmentCreate, GHLAppointmentResponse,
    GHLWorkflowTrigger, GHLWorkflowDesign, GHLWorkflowResponse,
    GHLTaskCreate, GHLNoteCreate,
    GHLSMSSend, GHLSMSResponse
)

router = APIRouter()


# Contact Management

@router.post("/contacts/sync", response_model=GHLContactResponse)
@track_request
async def sync_contact(
    contact: GHLContactSync,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Sync contact with GoHighLevel"""
    ghl_service = GoHighLevelService(db)
    
    try:
        result = await ghl_service.sync_contact(
            contact_data=contact.dict(),
            custom_fields=contact.custom_fields
        )
        
        return GHLContactResponse(**result)
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/contacts/{contact_id}/activities")
async def get_contact_activities(
    contact_id: str,
    activity_types: Optional[List[str]] = Query(None),
    limit: int = Query(100, le=500),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get contact activities from GoHighLevel"""
    ghl_service = GoHighLevelService(db)
    
    try:
        activities = await ghl_service.get_contact_activities(
            contact_id=contact_id,
            activity_types=activity_types,
            limit=limit
        )
        
        return JSONResponse(content={"activities": activities})
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Campaign Management

@router.post("/campaigns", response_model=GHLCampaignResponse)
@track_request
async def create_campaign(
    campaign: GHLCampaignCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Create campaign in GoHighLevel"""
    ghl_service = GoHighLevelService(db)
    
    try:
        result = await ghl_service.create_campaign(
            name=campaign.name,
            contacts=campaign.contact_ids,
            message_template=campaign.message_template,
            workflow_id=campaign.workflow_id
        )
        
        return GHLCampaignResponse(**result)
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# SMS Messaging

@router.post("/sms/send", response_model=GHLSMSResponse)
@track_request
async def send_sms(
    sms: GHLSMSSend,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Send SMS through GoHighLevel"""
    ghl_service = GoHighLevelService(db)
    
    try:
        result = await ghl_service.send_sms(
            contact_id=sms.contact_id,
            message=sms.message,
            template_id=sms.template_id,
            schedule_time=sms.schedule_time
        )
        
        return GHLSMSResponse(**result)
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Opportunity Management

@router.post("/opportunities", response_model=GHLOpportunityResponse)
@track_request
async def create_opportunity(
    opportunity: GHLOpportunityCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Create opportunity in GoHighLevel"""
    ghl_service = GoHighLevelService(db)
    
    try:
        result = await ghl_service.create_opportunity(
            contact_id=opportunity.contact_id,
            pipeline_id=opportunity.pipeline_id,
            stage_id=opportunity.stage_id,
            name=opportunity.name,
            value=opportunity.value,
            custom_fields=opportunity.custom_fields
        )
        
        return GHLOpportunityResponse(**result)
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/opportunities/{opportunity_id}/stage")
async def update_opportunity_stage(
    opportunity_id: str,
    update: GHLOpportunityUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Update opportunity stage"""
    ghl_service = GoHighLevelService(db)
    
    try:
        result = await ghl_service.update_opportunity_stage(
            opportunity_id=opportunity_id,
            new_stage_id=update.stage_id,
            notes=update.notes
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
    db: AsyncSession = Depends(get_db)
):
    """Schedule appointment in GoHighLevel"""
    ghl_service = GoHighLevelService(db)
    
    try:
        result = await ghl_service.schedule_appointment(
            contact_id=appointment.contact_id,
            calendar_id=appointment.calendar_id,
            start_time=appointment.start_time,
            duration_minutes=appointment.duration_minutes,
            title=appointment.title,
            notes=appointment.notes
        )
        
        return GHLAppointmentResponse(**result)
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Workflow Automation

@router.post("/workflows/trigger")
@track_request
async def trigger_workflow(
    trigger: GHLWorkflowTrigger,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Trigger a GoHighLevel workflow"""
    ghl_service = GoHighLevelService(db)
    
    try:
        result = await ghl_service.trigger_workflow(
            workflow_id=trigger.workflow_id,
            contact_id=trigger.contact_id,
            custom_data=trigger.custom_data
        )
        
        return JSONResponse(content=result)
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/workflows/design", response_model=GHLWorkflowResponse)
@track_request
async def design_workflow(
    design: GHLWorkflowDesign,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Design workflow using AI agent"""
    agent = GHLAutomationAgent()
    
    try:
        result = await agent.design_workflow(
            business_info=design.business_info,
            workflow_goal=design.workflow_goal,
            target_audience=design.target_audience,
            available_channels=design.available_channels
        )
        
        return GHLWorkflowResponse(**result)
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Task Management

@router.post("/tasks")
@track_request
async def create_task(
    task: GHLTaskCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Create task in GoHighLevel"""
    ghl_service = GoHighLevelService(db)
    
    try:
        result = await ghl_service.create_task(
            contact_id=task.contact_id,
            title=task.title,
            description=task.description,
            due_date=task.due_date,
            assigned_to=task.assigned_to
        )
        
        return JSONResponse(content=result)
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Notes

@router.post("/contacts/{contact_id}/notes")
@track_request
async def add_note(
    contact_id: str,
    note: GHLNoteCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Add note to contact"""
    ghl_service = GoHighLevelService(db)
    
    try:
        result = await ghl_service.add_note(
            contact_id=contact_id,
            note=note.note,
            user_id=note.user_id
        )
        
        return JSONResponse(content=result)
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Configuration

@router.get("/pipelines")
async def get_pipelines(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get all pipelines from GoHighLevel"""
    ghl_service = GoHighLevelService(db)
    
    try:
        pipelines = await ghl_service.get_pipelines()
        return JSONResponse(content={"pipelines": pipelines})
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/calendars")
async def get_calendars(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get all calendars from GoHighLevel"""
    ghl_service = GoHighLevelService(db)
    
    try:
        calendars = await ghl_service.get_calendars()
        return JSONResponse(content={"calendars": calendars})
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/custom-fields")
async def get_custom_fields(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get custom fields configuration"""
    ghl_service = GoHighLevelService(db)
    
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
    product_info: Dict[str, Any] = Body(...),
    sequence_length: int = Body(7),
    channels: List[str] = Body(["sms", "email"]),
    current_user: User = Depends(get_current_user)
):
    """Create AI-powered nurture sequence"""
    agent = GHLAutomationAgent()
    
    try:
        result = await agent.create_nurture_sequence(
            lead_source=lead_source,
            product_info=product_info,
            sequence_length=sequence_length,
            channels=channels
        )
        
        return JSONResponse(content=result)
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/ai/optimize-pipeline")
@track_request
async def optimize_pipeline(
    pipeline_data: Dict[str, Any] = Body(...),
    conversion_goals: Dict[str, float] = Body(...),
    current_user: User = Depends(get_current_user)
):
    """Optimize pipeline using AI"""
    agent = GHLAutomationAgent()
    
    try:
        result = await agent.optimize_pipeline(
            pipeline_data=pipeline_data,
            conversion_goals=conversion_goals
        )
        
        return JSONResponse(content=result)
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/ai/customer-journey")
@track_request
async def design_customer_journey(
    lifecycle_stage: str = Body(...),
    business_model: str = Body(...),
    journey_goals: List[str] = Body(...),
    current_user: User = Depends(get_current_user)
):
    """Design customer journey using AI"""
    agent = GHLAutomationAgent()
    
    try:
        result = await agent.design_customer_journey(
            customer_lifecycle_stage=lifecycle_stage,
            business_model=business_model,
            journey_goals=journey_goals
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
    current_user: User = Depends(get_current_user)
):
    """Optimize appointment workflow using AI"""
    agent = GHLAutomationAgent()
    
    try:
        result = await agent.optimize_appointment_workflow(
            appointment_type=appointment_type,
            current_show_rate=current_show_rate,
            target_show_rate=target_show_rate,
            appointment_value=appointment_value
        )
        
        return JSONResponse(content=result)
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))