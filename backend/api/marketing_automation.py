"""
Marketing Automation API Endpoints
Revolutionary AI-powered automation that exceeds HubSpot, Marketo, and all competitors
"""

from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, Query, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, func
from pydantic import BaseModel, Field
import uuid

from core.database import get_db
from core.security import get_current_active_user
from models import User, Workspace
from services.marketing_automation_service import MarketingAutomationService
from models.marketing_automation import (
    Workflow, WorkflowTrigger, WorkflowAction, WorkflowBranch,
    WorkflowEnrollment, ActionExecution, Contact, ContactList,
    ListMembership, ContactActivity, WorkflowTemplate,
    WorkflowStatus, TriggerType, ActionType, EnrollmentStatus
)

router = APIRouter()


# Request/Response Models

class WorkflowCreate(BaseModel):
    """Create workflow request"""
    name: str
    description: Optional[str] = None
    category: str = "general"  # nurture, onboarding, re-engagement, etc.
    goal: Optional[str] = None
    ai_optimized: bool = True
    ai_personalization: bool = True
    ai_timing: bool = True
    triggers: List[Dict[str, Any]]
    actions: List[Dict[str, Any]]


class WorkflowUpdate(BaseModel):
    """Update workflow request"""
    name: Optional[str] = None
    description: Optional[str] = None
    status: Optional[WorkflowStatus] = None
    ai_optimized: Optional[bool] = None
    ai_personalization_enabled: Optional[bool] = None
    ai_timing_optimization: Optional[bool] = None


class ContactCreate(BaseModel):
    """Create/update contact request"""
    email: str
    phone: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    source: str = "manual"
    lifecycle_stage: str = "subscriber"
    properties: Dict[str, Any] = {}


class ContactEnroll(BaseModel):
    """Enroll contact in workflow"""
    contact_id: str
    trigger_type: str
    trigger_data: Dict[str, Any] = {}


class ListCreate(BaseModel):
    """Create contact list"""
    name: str
    description: Optional[str] = None
    is_dynamic: bool = False
    criteria: Dict[str, Any] = {}
    ai_segmentation: bool = False
    goal: Optional[str] = None  # For AI segmentation


class ListAddMembers(BaseModel):
    """Add members to list"""
    contact_ids: List[str]


class ActivityTrack(BaseModel):
    """Track contact activity"""
    contact_id: str
    activity_type: str
    activity_data: Dict[str, Any] = {}
    source: Optional[str] = None
    source_id: Optional[str] = None


# Workflow Management

@router.post("/workflows")
async def create_workflow(
    workspace_id: str,
    request: WorkflowCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Create AI-optimized workflow"""
    
    service = MarketingAutomationService()
    
    workflow = await service.create_workflow(
        workspace_id=workspace_id,
        workflow_data=request.dict(),
        db=db
    )
    
    return {
        "workflow_id": str(workflow.id),
        "name": workflow.name,
        "status": workflow.status,
        "ai_recommendations": workflow.ai_recommendations,
        "message": "Workflow created successfully"
    }


@router.get("/workflows")
async def get_workflows(
    workspace_id: str,
    status: Optional[WorkflowStatus] = None,
    category: Optional[str] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get all workflows"""
    
    query = select(Workflow).where(Workflow.workspace_id == workspace_id)
    
    if status:
        query = query.where(Workflow.status == status)
    if category:
        query = query.where(Workflow.category == category)
    
    result = await db.execute(query.order_by(Workflow.created_at.desc()))
    workflows = result.scalars().all()
    
    return {
        "workflows": [
            {
                "id": str(w.id),
                "name": w.name,
                "description": w.description,
                "category": w.category,
                "status": w.status,
                "total_enrolled": w.total_enrolled,
                "currently_active": w.currently_active,
                "conversion_rate": w.conversion_rate,
                "ai_score": w.ai_performance_score,
                "created_at": w.created_at
            }
            for w in workflows
        ]
    }


@router.get("/workflows/{workflow_id}")
async def get_workflow(
    workflow_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get workflow details"""
    
    result = await db.execute(
        select(Workflow).where(Workflow.id == workflow_id)
    )
    workflow = result.scalar_one_or_none()
    
    if not workflow:
        raise HTTPException(status_code=404, detail="Workflow not found")
    
    # Get triggers
    triggers_result = await db.execute(
        select(WorkflowTrigger).where(WorkflowTrigger.workflow_id == workflow_id)
    )
    triggers = triggers_result.scalars().all()
    
    # Get actions
    actions_result = await db.execute(
        select(WorkflowAction)
        .where(WorkflowAction.workflow_id == workflow_id)
        .order_by(WorkflowAction.position)
    )
    actions = actions_result.scalars().all()
    
    return {
        "workflow": {
            "id": str(workflow.id),
            "name": workflow.name,
            "description": workflow.description,
            "category": workflow.category,
            "goal": workflow.goal,
            "status": workflow.status,
            "ai_optimized": workflow.ai_optimized,
            "ai_personalization_enabled": workflow.ai_personalization_enabled,
            "ai_timing_optimization": workflow.ai_timing_optimization,
            "performance": {
                "total_enrolled": workflow.total_enrolled,
                "currently_active": workflow.currently_active,
                "total_completed": workflow.total_completed,
                "conversion_rate": workflow.conversion_rate,
                "engagement_rate": workflow.engagement_rate,
                "revenue_generated": workflow.revenue_generated,
                "ai_score": workflow.ai_performance_score
            },
            "ai_recommendations": workflow.ai_recommendations
        },
        "triggers": [
            {
                "id": str(t.id),
                "type": t.trigger_type,
                "name": t.trigger_name,
                "criteria": t.criteria,
                "times_triggered": t.times_triggered
            }
            for t in triggers
        ],
        "actions": [
            {
                "id": str(a.id),
                "type": a.action_type,
                "name": a.action_name,
                "position": a.position,
                "config": a.config,
                "delay_minutes": a.delay_minutes,
                "conditions": a.conditions,
                "executions": a.times_executed,
                "success_rate": (a.success_count / a.times_executed * 100) if a.times_executed > 0 else 0
            }
            for a in actions
        ]
    }


@router.patch("/workflows/{workflow_id}")
async def update_workflow(
    workflow_id: str,
    request: WorkflowUpdate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Update workflow"""
    
    result = await db.execute(
        select(Workflow).where(Workflow.id == workflow_id)
    )
    workflow = result.scalar_one_or_none()
    
    if not workflow:
        raise HTTPException(status_code=404, detail="Workflow not found")
    
    # Update fields
    update_data = request.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(workflow, field, value)
    
    # Track activation
    if request.status == WorkflowStatus.ACTIVE and not workflow.activated_at:
        workflow.activated_at = datetime.utcnow()
    
    workflow.updated_at = datetime.utcnow()
    
    await db.commit()
    
    return {
        "workflow_id": str(workflow.id),
        "status": workflow.status,
        "message": "Workflow updated successfully"
    }


@router.delete("/workflows/{workflow_id}")
async def delete_workflow(
    workflow_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Delete workflow"""
    
    result = await db.execute(
        select(Workflow).where(Workflow.id == workflow_id)
    )
    workflow = result.scalar_one_or_none()
    
    if not workflow:
        raise HTTPException(status_code=404, detail="Workflow not found")
    
    # Check if has active enrollments
    if workflow.currently_active > 0:
        raise HTTPException(
            status_code=400,
            detail="Cannot delete workflow with active enrollments"
        )
    
    await db.delete(workflow)
    await db.commit()
    
    return {"message": "Workflow deleted successfully"}


# Contact Enrollment

@router.post("/workflows/{workflow_id}/enroll")
async def enroll_contact(
    workflow_id: str,
    request: ContactEnroll,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Enroll contact in workflow"""
    
    service = MarketingAutomationService()
    
    enrollment = await service.enroll_contact(
        workflow_id=workflow_id,
        contact_id=request.contact_id,
        trigger_data=request.dict(),
        db=db
    )
    
    return {
        "enrollment_id": str(enrollment.id),
        "status": enrollment.status,
        "likelihood_to_convert": enrollment.likelihood_to_convert,
        "recommended_path": enrollment.recommended_path,
        "message": "Contact enrolled successfully"
    }


@router.get("/workflows/{workflow_id}/enrollments")
async def get_workflow_enrollments(
    workflow_id: str,
    status: Optional[EnrollmentStatus] = None,
    limit: int = Query(50, le=100),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get workflow enrollments"""
    
    query = select(WorkflowEnrollment).where(
        WorkflowEnrollment.workflow_id == workflow_id
    )
    
    if status:
        query = query.where(WorkflowEnrollment.status == status)
    
    result = await db.execute(
        query.order_by(WorkflowEnrollment.enrolled_at.desc()).limit(limit)
    )
    enrollments = result.scalars().all()
    
    # Get contact details
    contact_ids = [e.contact_id for e in enrollments]
    contacts_result = await db.execute(
        select(Contact).where(Contact.id.in_(contact_ids))
    )
    contacts = {str(c.id): c for c in contacts_result.scalars().all()}
    
    return {
        "enrollments": [
            {
                "id": str(e.id),
                "contact": {
                    "id": str(e.contact_id),
                    "email": contacts.get(str(e.contact_id), {}).email,
                    "name": f"{contacts.get(str(e.contact_id), {}).first_name} {contacts.get(str(e.contact_id), {}).last_name}".strip()
                },
                "status": e.status,
                "enrolled_at": e.enrolled_at,
                "current_step": e.current_step,
                "actions_completed": e.actions_completed,
                "engagement_score": e.engagement_score,
                "likelihood_to_convert": e.likelihood_to_convert,
                "revenue_attributed": e.revenue_attributed
            }
            for e in enrollments
        ]
    }


# Contact Management

@router.post("/contacts")
async def create_or_update_contact(
    workspace_id: str,
    request: ContactCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Create or update contact with AI enrichment"""
    
    service = MarketingAutomationService()
    
    contact = await service.create_or_update_contact(
        workspace_id=workspace_id,
        contact_data=request.dict(),
        db=db
    )
    
    return {
        "contact_id": str(contact.id),
        "email": contact.email,
        "lifecycle_stage": contact.lifecycle_stage,
        "lead_score": contact.lead_score,
        "engagement_score": contact.engagement_score,
        "propensity_to_buy": contact.propensity_to_buy,
        "predicted_ltv": contact.predicted_ltv,
        "best_channel": contact.best_channel,
        "best_send_time": contact.best_send_time,
        "interests": contact.interests
    }


@router.get("/contacts")
async def get_contacts(
    workspace_id: str,
    lifecycle_stage: Optional[str] = None,
    min_score: Optional[int] = None,
    search: Optional[str] = None,
    limit: int = Query(50, le=100),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get contacts with filters"""
    
    query = select(Contact).where(Contact.workspace_id == workspace_id)
    
    if lifecycle_stage:
        query = query.where(Contact.lifecycle_stage == lifecycle_stage)
    if min_score:
        query = query.where(Contact.lead_score >= min_score)
    if search:
        query = query.where(
            func.lower(Contact.email).contains(search.lower()) |
            func.lower(Contact.first_name).contains(search.lower()) |
            func.lower(Contact.last_name).contains(search.lower())
        )
    
    result = await db.execute(
        query.order_by(Contact.created_at.desc()).limit(limit)
    )
    contacts = result.scalars().all()
    
    return {
        "contacts": [
            {
                "id": str(c.id),
                "email": c.email,
                "name": f"{c.first_name} {c.last_name}".strip(),
                "lifecycle_stage": c.lifecycle_stage,
                "lead_score": c.lead_score,
                "engagement_score": c.engagement_score,
                "propensity_to_buy": c.propensity_to_buy,
                "predicted_ltv": c.predicted_ltv,
                "last_activity": c.last_activity_at,
                "created_at": c.created_at
            }
            for c in contacts
        ]
    }


@router.get("/contacts/{contact_id}")
async def get_contact(
    contact_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get contact details"""
    
    result = await db.execute(
        select(Contact).where(Contact.id == contact_id)
    )
    contact = result.scalar_one_or_none()
    
    if not contact:
        raise HTTPException(status_code=404, detail="Contact not found")
    
    # Get recent activities
    activities_result = await db.execute(
        select(ContactActivity)
        .where(ContactActivity.contact_id == contact_id)
        .order_by(ContactActivity.occurred_at.desc())
        .limit(20)
    )
    activities = activities_result.scalars().all()
    
    # Get workflow enrollments
    enrollments_result = await db.execute(
        select(WorkflowEnrollment)
        .where(WorkflowEnrollment.contact_id == contact_id)
        .order_by(WorkflowEnrollment.enrolled_at.desc())
    )
    enrollments = enrollments_result.scalars().all()
    
    return {
        "contact": {
            "id": str(contact.id),
            "email": contact.email,
            "phone": contact.phone,
            "first_name": contact.first_name,
            "last_name": contact.last_name,
            "source": contact.source,
            "lifecycle_stage": contact.lifecycle_stage,
            "lead_status": contact.lead_status,
            "properties": contact.properties,
            "scores": {
                "lead_score": contact.lead_score,
                "engagement_score": contact.engagement_score,
                "propensity_to_buy": contact.propensity_to_buy,
                "churn_risk": contact.churn_risk
            },
            "ai_insights": {
                "predicted_ltv": contact.predicted_ltv,
                "best_channel": contact.best_channel,
                "best_send_time": contact.best_send_time,
                "interests": contact.interests
            },
            "activity_summary": {
                "last_activity": contact.last_activity_at,
                "emails_sent": contact.total_emails_sent,
                "emails_opened": contact.total_emails_opened,
                "emails_clicked": contact.total_emails_clicked,
                "total_revenue": contact.total_revenue
            },
            "consent": {
                "email_opted_in": contact.email_opted_in,
                "sms_opted_in": contact.sms_opted_in
            },
            "created_at": contact.created_at,
            "updated_at": contact.updated_at
        },
        "recent_activities": [
            {
                "id": str(a.id),
                "type": a.activity_type,
                "data": a.activity_data,
                "source": a.source,
                "occurred_at": a.occurred_at
            }
            for a in activities
        ],
        "workflow_enrollments": [
            {
                "id": str(e.id),
                "workflow_id": str(e.workflow_id),
                "status": e.status,
                "enrolled_at": e.enrolled_at,
                "current_step": e.current_step,
                "engagement_score": e.engagement_score
            }
            for e in enrollments
        ]
    }


# List Management

@router.post("/lists")
async def create_list(
    workspace_id: str,
    request: ListCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Create contact list with optional AI segmentation"""
    
    service = MarketingAutomationService()
    
    contact_list = await service.create_dynamic_list(
        workspace_id=workspace_id,
        list_data=request.dict(),
        db=db
    )
    
    return {
        "list_id": str(contact_list.id),
        "name": contact_list.name,
        "is_dynamic": contact_list.is_dynamic,
        "total_contacts": contact_list.total_contacts,
        "message": "List created successfully"
    }


@router.get("/lists")
async def get_lists(
    workspace_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get all contact lists"""
    
    result = await db.execute(
        select(ContactList)
        .where(ContactList.workspace_id == workspace_id)
        .order_by(ContactList.created_at.desc())
    )
    lists = result.scalars().all()
    
    return {
        "lists": [
            {
                "id": str(l.id),
                "name": l.name,
                "description": l.description,
                "is_dynamic": l.is_dynamic,
                "total_contacts": l.total_contacts,
                "ai_segmentation": l.ai_segmentation,
                "created_at": l.created_at
            }
            for l in lists
        ]
    }


@router.post("/lists/{list_id}/members")
async def add_list_members(
    list_id: str,
    request: ListAddMembers,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Add members to static list"""
    
    # Get list
    result = await db.execute(
        select(ContactList).where(ContactList.id == list_id)
    )
    contact_list = result.scalar_one_or_none()
    
    if not contact_list:
        raise HTTPException(status_code=404, detail="List not found")
    
    if contact_list.is_dynamic:
        raise HTTPException(
            status_code=400,
            detail="Cannot manually add members to dynamic list"
        )
    
    # Add members
    added = 0
    for contact_id in request.contact_ids:
        # Check if already member
        existing = await db.execute(
            select(ListMembership).where(
                and_(
                    ListMembership.list_id == list_id,
                    ListMembership.contact_id == contact_id
                )
            )
        )
        
        if not existing.scalar_one_or_none():
            membership = ListMembership(
                list_id=list_id,
                contact_id=contact_id,
                added_by='manual'
            )
            db.add(membership)
            added += 1
    
    contact_list.total_contacts += added
    await db.commit()
    
    return {
        "members_added": added,
        "total_contacts": contact_list.total_contacts
    }


# Activity Tracking

@router.post("/activities/track")
async def track_activity(
    request: ActivityTrack,
    db: AsyncSession = Depends(get_db)
):
    """Track contact activity"""
    
    activity = ContactActivity(
        contact_id=request.contact_id,
        activity_type=request.activity_type,
        activity_data=request.activity_data,
        source=request.source,
        source_id=request.source_id
    )
    
    db.add(activity)
    
    # Update contact last activity
    result = await db.execute(
        select(Contact).where(Contact.id == request.contact_id)
    )
    contact = result.scalar_one_or_none()
    
    if contact:
        contact.last_activity_at = datetime.utcnow()
        
        # Update specific counters
        if request.activity_type == 'email_open':
            contact.total_emails_opened += 1
        elif request.activity_type == 'email_click':
            contact.total_emails_clicked += 1
    
    await db.commit()
    
    return {
        "activity_id": str(activity.id),
        "message": "Activity tracked successfully"
    }


# Templates

@router.get("/templates")
async def get_workflow_templates(
    category: Optional[str] = None,
    industry: Optional[str] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get AI-optimized workflow templates"""
    
    service = MarketingAutomationService()
    
    templates = await service.get_workflow_templates(
        category=category,
        industry=industry,
        db=db
    )
    
    return {"templates": templates}


@router.post("/templates/{template_id}/use")
async def use_workflow_template(
    workspace_id: str,
    template_id: str,
    name: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Create workflow from template"""
    
    # Get template (in production, from database)
    service = MarketingAutomationService()
    templates = await service.get_workflow_templates()
    
    template = None
    for t in templates:
        if t.get('name') == template_id:  # Simplified
            template = t
            break
    
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")
    
    # Create workflow from template
    workflow_data = template['workflow']
    workflow_data['name'] = name
    
    workflow = await service.create_workflow(
        workspace_id=workspace_id,
        workflow_data=workflow_data,
        db=db
    )
    
    return {
        "workflow_id": str(workflow.id),
        "name": workflow.name,
        "message": "Workflow created from template"
    }


# Analytics

@router.get("/workflows/{workflow_id}/analytics")
async def get_workflow_analytics(
    workflow_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get workflow performance analytics"""
    
    service = MarketingAutomationService()
    
    analytics = await service.analyze_workflow_performance(
        workflow_id=workflow_id,
        db=db
    )
    
    return analytics


@router.get("/analytics/engagement")
async def get_engagement_analytics(
    workspace_id: str,
    start_date: datetime = Query(...),
    end_date: datetime = Query(...),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get overall engagement analytics"""
    
    # Get contacts with activity in date range
    result = await db.execute(
        select(Contact).where(
            and_(
                Contact.workspace_id == workspace_id,
                Contact.last_activity_at >= start_date,
                Contact.last_activity_at <= end_date
            )
        )
    )
    contacts = result.scalars().all()
    
    # Calculate metrics
    total_contacts = len(contacts)
    avg_engagement = sum(c.engagement_score for c in contacts) / total_contacts if total_contacts > 0 else 0
    highly_engaged = len([c for c in contacts if c.engagement_score > 70])
    at_risk = len([c for c in contacts if c.churn_risk > 60])
    
    # Channel performance
    channel_stats = {
        'email': len([c for c in contacts if c.best_channel == 'email']),
        'sms': len([c for c in contacts if c.best_channel == 'sms']),
        'whatsapp': len([c for c in contacts if c.best_channel == 'whatsapp'])
    }
    
    return {
        "date_range": {
            "start": start_date,
            "end": end_date
        },
        "summary": {
            "total_contacts": total_contacts,
            "avg_engagement_score": avg_engagement,
            "highly_engaged": highly_engaged,
            "at_risk": at_risk
        },
        "channel_performance": channel_stats,
        "lifecycle_distribution": {
            "subscriber": len([c for c in contacts if c.lifecycle_stage == 'subscriber']),
            "lead": len([c for c in contacts if c.lifecycle_stage == 'lead']),
            "mql": len([c for c in contacts if c.lifecycle_stage == 'mql']),
            "sql": len([c for c in contacts if c.lifecycle_stage == 'sql']),
            "customer": len([c for c in contacts if c.lifecycle_stage == 'customer'])
        },
        "ai_insights": [
            f"{highly_engaged / total_contacts * 100:.1f}% of contacts are highly engaged" if total_contacts > 0 else "No activity in period",
            f"{at_risk} contacts show high churn risk - consider re-engagement campaign" if at_risk > 0 else "Churn risk is low",
            f"Email remains the dominant channel ({channel_stats['email'] / total_contacts * 100:.1f}%)" if total_contacts > 0 else "No channel preference data"
        ]
    }


@router.get("/analytics/revenue")
async def get_revenue_analytics(
    workspace_id: str,
    attribution_source: str = "workflow",
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get revenue attribution analytics"""
    
    # Get workflows with revenue
    result = await db.execute(
        select(Workflow).where(
            and_(
                Workflow.workspace_id == workspace_id,
                Workflow.revenue_generated > 0
            )
        ).order_by(Workflow.revenue_generated.desc())
    )
    workflows = result.scalars().all()
    
    # Get top performing enrollments
    enrollments_result = await db.execute(
        select(WorkflowEnrollment)
        .join(Workflow)
        .where(
            and_(
                Workflow.workspace_id == workspace_id,
                WorkflowEnrollment.revenue_attributed > 0
            )
        )
        .order_by(WorkflowEnrollment.revenue_attributed.desc())
        .limit(10)
    )
    top_enrollments = enrollments_result.scalars().all()
    
    total_revenue = sum(w.revenue_generated for w in workflows)
    
    return {
        "total_revenue_attributed": total_revenue,
        "top_workflows": [
            {
                "id": str(w.id),
                "name": w.name,
                "revenue": w.revenue_generated,
                "roi": (w.revenue_generated / (w.total_enrolled * 10)) * 100 if w.total_enrolled > 0 else 0,
                "conversion_rate": w.conversion_rate
            }
            for w in workflows[:5]
        ],
        "revenue_by_lifecycle_stage": {
            "mql_to_sql": sum(e.revenue_attributed for e in top_enrollments if e.trigger_type == 'lead_score'),
            "customer_nurture": sum(e.revenue_attributed for e in top_enrollments if e.trigger_type == 'list_membership'),
            "re_engagement": sum(e.revenue_attributed for e in top_enrollments if e.trigger_type == 'engagement')
        }
    }