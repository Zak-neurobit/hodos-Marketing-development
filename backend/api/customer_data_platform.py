"""
Customer Data Platform API Endpoints
Revolutionary unified customer intelligence that exceeds all CDP solutions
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
from services.customer_data_platform_service import CustomerDataPlatformService
from models.customer_data_platform import (
    UnifiedCustomerProfile, CustomerIdentity, CustomerEvent,
    CustomerAttribute, CustomerJourney, CustomerSegment,
    SegmentMembership, DataSource, IdentityResolution,
    CustomerInsight, DataPrivacyRequest,
    IdentityType, EventType, SegmentType, DataQuality
)

router = APIRouter()


# Request/Response Models

class ProfileCreate(BaseModel):
    """Create/update customer profile"""
    identities: Dict[str, Any]  # email, phone, user_id, etc.
    attributes: Dict[str, Any] = {}  # first_name, last_name, company, etc.
    source: str = "api"


class EventTrack(BaseModel):
    """Track customer event"""
    identities: Dict[str, Any]  # At least one identity required
    event_type: str
    event_name: Optional[str] = None
    properties: Dict[str, Any] = {}
    channel: Optional[str] = None
    source: Optional[str] = None
    campaign_id: Optional[str] = None
    session_id: Optional[str] = None
    device_type: Optional[str] = None
    browser: Optional[str] = None
    os: Optional[str] = None
    ip_address: Optional[str] = None
    location: Dict[str, Any] = {}
    revenue: float = 0.0
    timestamp: Optional[datetime] = None


class SegmentCreate(BaseModel):
    """Create customer segment"""
    name: str
    description: Optional[str] = None
    type: SegmentType = SegmentType.BEHAVIORAL
    criteria: Dict[str, Any]
    is_dynamic: bool = True


class DataSourceCreate(BaseModel):
    """Configure data source"""
    name: str
    source_type: str  # crm, website, app, email, etc.
    connection_type: str = "api"  # api, webhook, batch, stream
    config: Dict[str, Any] = {}
    mapping_rules: Dict[str, Any] = {}
    sync_frequency: str = "daily"


class PrivacyRequest(BaseModel):
    """Privacy request (GDPR/CCPA)"""
    email: str
    type: str  # access, deletion, correction, portability
    source: str = "web"
    corrections: Optional[Dict[str, Any]] = None


class ProfileFilter(BaseModel):
    """Filter profiles"""
    segment_id: Optional[str] = None
    min_ltv: Optional[float] = None
    max_ltv: Optional[float] = None
    min_engagement: Optional[float] = None
    has_email: Optional[bool] = None
    has_phone: Optional[bool] = None
    created_after: Optional[datetime] = None
    created_before: Optional[datetime] = None


# Profile Management

@router.post("/profiles")
async def create_or_update_profile(
    workspace_id: str,
    request: ProfileCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Create or update unified customer profile"""
    
    if not request.identities:
        raise HTTPException(
            status_code=400,
            detail="At least one identity is required"
        )
    
    service = CustomerDataPlatformService()
    
    profile = await service.create_or_update_profile(
        workspace_id=workspace_id,
        identity_data=request.identities,
        attributes=request.attributes,
        db=db
    )
    
    return {
        "profile_id": str(profile.id),
        "customer_id": profile.customer_id,
        "is_new": profile.created_at == profile.updated_at,
        "identities": len(profile.identities),
        "data_quality": profile.data_quality_score,
        "segments": profile.segments,
        "predictions": {
            "churn_probability": profile.churn_probability,
            "upsell_probability": profile.upsell_probability,
            "predicted_ltv": profile.predicted_ltv,
            "next_best_action": profile.next_best_action
        }
    }


@router.get("/profiles")
async def get_profiles(
    workspace_id: str,
    filters: ProfileFilter = Depends(),
    limit: int = Query(50, le=100),
    offset: int = 0,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get customer profiles with filters"""
    
    query = select(UnifiedCustomerProfile).where(
        UnifiedCustomerProfile.workspace_id == workspace_id
    )
    
    # Apply filters
    if filters.segment_id:
        query = query.join(SegmentMembership).where(
            and_(
                SegmentMembership.segment_id == filters.segment_id,
                SegmentMembership.is_active == True
            )
        )
    
    if filters.min_ltv is not None:
        query = query.where(UnifiedCustomerProfile.lifetime_value >= filters.min_ltv)
    if filters.max_ltv is not None:
        query = query.where(UnifiedCustomerProfile.lifetime_value <= filters.max_ltv)
    
    if filters.min_engagement is not None:
        query = query.where(UnifiedCustomerProfile.engagement_score >= filters.min_engagement)
    
    if filters.has_email is not None:
        if filters.has_email:
            query = query.where(UnifiedCustomerProfile.email.isnot(None))
        else:
            query = query.where(UnifiedCustomerProfile.email.is_(None))
    
    if filters.created_after:
        query = query.where(UnifiedCustomerProfile.created_at >= filters.created_after)
    if filters.created_before:
        query = query.where(UnifiedCustomerProfile.created_at <= filters.created_before)
    
    # Get total count
    count_result = await db.execute(
        select(func.count()).select_from(query.subquery())
    )
    total_count = count_result.scalar()
    
    # Get profiles
    result = await db.execute(
        query
        .order_by(UnifiedCustomerProfile.lifetime_value.desc())
        .limit(limit)
        .offset(offset)
    )
    profiles = result.scalars().all()
    
    return {
        "profiles": [
            {
                "id": str(p.id),
                "customer_id": p.customer_id,
                "name": f"{p.first_name or ''} {p.last_name or ''}".strip() or "Anonymous",
                "email": p.email,
                "phone": p.phone,
                "company": p.company,
                "lifetime_value": p.lifetime_value,
                "engagement_score": p.engagement_score,
                "segments": p.segments,
                "last_seen": p.last_seen_at,
                "data_quality": p.data_quality_score,
                "predictions": {
                    "churn_risk": p.churn_probability,
                    "upsell_opportunity": p.upsell_probability,
                    "predicted_ltv": p.predicted_ltv
                }
            }
            for p in profiles
        ],
        "pagination": {
            "total": total_count,
            "limit": limit,
            "offset": offset,
            "has_more": offset + limit < total_count
        }
    }


@router.get("/profiles/{profile_id}")
async def get_profile_details(
    profile_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get detailed customer profile"""
    
    # Get profile
    result = await db.execute(
        select(UnifiedCustomerProfile).where(UnifiedCustomerProfile.id == profile_id)
    )
    profile = result.scalar_one_or_none()
    
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    
    # Get identities
    identities_result = await db.execute(
        select(CustomerIdentity)
        .where(CustomerIdentity.profile_id == profile_id)
        .order_by(CustomerIdentity.is_primary.desc())
    )
    identities = identities_result.scalars().all()
    
    # Get recent events
    events_result = await db.execute(
        select(CustomerEvent)
        .where(CustomerEvent.profile_id == profile_id)
        .order_by(CustomerEvent.occurred_at.desc())
        .limit(20)
    )
    events = events_result.scalars().all()
    
    # Get active journeys
    journeys_result = await db.execute(
        select(CustomerJourney)
        .where(
            and_(
                CustomerJourney.profile_id == profile_id,
                CustomerJourney.journey_status == 'active'
            )
        )
    )
    journeys = journeys_result.scalars().all()
    
    # Get insights
    insights_result = await db.execute(
        select(CustomerInsight)
        .where(
            and_(
                CustomerInsight.profile_id == profile_id,
                CustomerInsight.is_active == True
            )
        )
        .order_by(CustomerInsight.generated_at.desc())
        .limit(5)
    )
    insights = insights_result.scalars().all()
    
    # Get segment memberships
    segments_result = await db.execute(
        select(CustomerSegment)
        .join(SegmentMembership)
        .where(
            and_(
                SegmentMembership.profile_id == profile_id,
                SegmentMembership.is_active == True
            )
        )
    )
    segments = segments_result.scalars().all()
    
    return {
        "profile": {
            "id": str(profile.id),
            "customer_id": profile.customer_id,
            "personal_info": {
                "first_name": profile.first_name,
                "last_name": profile.last_name,
                "email": profile.email,
                "phone": profile.phone,
                "company": profile.company,
                "job_title": profile.job_title
            },
            "location": {
                "city": profile.city,
                "state": profile.state,
                "country": profile.country,
                "timezone": profile.timezone
            },
            "metrics": {
                "lifetime_value": profile.lifetime_value,
                "total_spent": profile.total_spent,
                "order_count": profile.order_count,
                "avg_order_value": profile.avg_order_value
            },
            "scores": {
                "engagement": profile.engagement_score,
                "activity": profile.activity_score,
                "loyalty": profile.loyalty_score,
                "advocacy": profile.advocacy_score,
                "data_completeness": profile.data_completeness,
                "data_quality": profile.data_quality_score
            },
            "predictions": {
                "churn_probability": profile.churn_probability,
                "upsell_probability": profile.upsell_probability,
                "predicted_ltv": profile.predicted_ltv,
                "next_best_action": profile.next_best_action,
                "next_purchase_date": profile.next_purchase_date
            },
            "preferences": {
                "communication": profile.communication_preferences,
                "products": profile.product_preferences,
                "content": profile.content_preferences
            },
            "privacy": {
                "gdpr_consent": profile.gdpr_consent,
                "ccpa_consent": profile.ccpa_consent,
                "marketing_consent": profile.marketing_consent
            },
            "timestamps": {
                "first_seen": profile.first_seen_at,
                "last_seen": profile.last_seen_at,
                "created": profile.created_at,
                "updated": profile.updated_at
            }
        },
        "identities": [
            {
                "id": str(i.id),
                "type": i.identity_type,
                "value": i.identity_value,
                "source": i.source,
                "is_verified": i.is_verified,
                "is_primary": i.is_primary,
                "confidence": i.confidence_score
            }
            for i in identities
        ],
        "recent_events": [
            {
                "id": str(e.id),
                "type": e.event_type,
                "name": e.event_name,
                "channel": e.channel,
                "revenue": e.revenue_impact,
                "intent_score": e.intent_score,
                "anomaly_score": e.anomaly_score,
                "occurred_at": e.occurred_at
            }
            for e in events
        ],
        "active_journeys": [
            {
                "id": str(j.id),
                "type": j.journey_type,
                "started": j.started_at,
                "current_step": j.current_step,
                "progress": f"{j.completed_steps}/{j.total_steps}",
                "success_probability": j.success_probability
            }
            for j in journeys
        ],
        "insights": [
            {
                "id": str(i.id),
                "type": i.insight_type,
                "title": i.title,
                "description": i.description,
                "impact": i.business_impact,
                "actions": i.recommended_actions,
                "confidence": i.confidence
            }
            for i in insights
        ],
        "segments": [
            {
                "id": str(s.id),
                "name": s.name,
                "type": s.segment_type
            }
            for s in segments
        ]
    }


@router.delete("/profiles/{profile_id}")
async def delete_profile(
    profile_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Delete customer profile (GDPR compliance)"""
    
    result = await db.execute(
        select(UnifiedCustomerProfile).where(UnifiedCustomerProfile.id == profile_id)
    )
    profile = result.scalar_one_or_none()
    
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    
    # Mark for deletion
    profile.data_deletion_requested = True
    
    # Create privacy request record
    privacy_request = DataPrivacyRequest(
        profile_id=profile_id,
        request_type='deletion',
        request_source='api',
        requestor_email=current_user.email,
        status='processing'
    )
    db.add(privacy_request)
    
    await db.commit()
    
    return {"message": "Profile marked for deletion", "request_id": str(privacy_request.id)}


# Event Tracking

@router.post("/events/track")
async def track_event(
    workspace_id: str,
    request: EventTrack,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
):
    """Track customer event"""
    
    service = CustomerDataPlatformService()
    
    event_data = request.dict()
    event_data['workspace_id'] = workspace_id
    event_data['timestamp'] = event_data.get('timestamp') or datetime.utcnow()
    
    event = await service.track_event(
        workspace_id=workspace_id,
        event_data=event_data,
        db=db
    )
    
    # Queue for real-time processing
    if event.intent_score > 80 or event.anomaly_score > 80:
        background_tasks.add_task(
            process_high_value_event,
            event.id,
            db
        )
    
    return {
        "event_id": str(event.id),
        "profile_id": str(event.profile_id),
        "intent_score": event.intent_score,
        "anomaly_score": event.anomaly_score,
        "message": "Event tracked successfully"
    }


@router.post("/events/batch")
async def track_events_batch(
    workspace_id: str,
    events: List[EventTrack],
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Track multiple events in batch"""
    
    service = CustomerDataPlatformService()
    
    results = []
    errors = []
    
    for i, event_request in enumerate(events):
        try:
            event_data = event_request.dict()
            event_data['workspace_id'] = workspace_id
            event_data['timestamp'] = event_data.get('timestamp') or datetime.utcnow()
            
            event = await service.track_event(
                workspace_id=workspace_id,
                event_data=event_data,
                db=db
            )
            
            results.append({
                "index": i,
                "event_id": str(event.id),
                "profile_id": str(event.profile_id)
            })
            
        except Exception as e:
            errors.append({
                "index": i,
                "error": str(e)
            })
    
    await db.commit()
    
    return {
        "processed": len(results),
        "errors": len(errors),
        "results": results,
        "errors_detail": errors
    }


@router.get("/events")
async def get_events(
    workspace_id: str,
    profile_id: Optional[str] = None,
    event_type: Optional[str] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    limit: int = Query(50, le=500),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get customer events"""
    
    query = select(CustomerEvent).join(UnifiedCustomerProfile).where(
        UnifiedCustomerProfile.workspace_id == workspace_id
    )
    
    if profile_id:
        query = query.where(CustomerEvent.profile_id == profile_id)
    if event_type:
        query = query.where(CustomerEvent.event_type == event_type)
    if start_date:
        query = query.where(CustomerEvent.occurred_at >= start_date)
    if end_date:
        query = query.where(CustomerEvent.occurred_at <= end_date)
    
    result = await db.execute(
        query
        .order_by(CustomerEvent.occurred_at.desc())
        .limit(limit)
    )
    events = result.scalars().all()
    
    return {
        "events": [
            {
                "id": str(e.id),
                "profile_id": str(e.profile_id),
                "type": e.event_type,
                "name": e.event_name,
                "properties": e.properties,
                "channel": e.channel,
                "source": e.source,
                "revenue": e.revenue_impact,
                "scores": {
                    "intent": e.intent_score,
                    "anomaly": e.anomaly_score
                },
                "occurred_at": e.occurred_at
            }
            for e in events
        ]
    }


# Segmentation

@router.post("/segments")
async def create_segment(
    workspace_id: str,
    request: SegmentCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Create customer segment"""
    
    service = CustomerDataPlatformService()
    
    segment = await service.create_segment(
        workspace_id=workspace_id,
        segment_data=request.dict(),
        db=db
    )
    
    return {
        "segment_id": str(segment.id),
        "name": segment.name,
        "type": segment.segment_type,
        "member_count": segment.member_count,
        "total_revenue": segment.total_revenue,
        "avg_ltv": segment.avg_ltv,
        "ai_insights": segment.ai_insights,
        "recommended_actions": segment.recommended_actions
    }


@router.get("/segments")
async def get_segments(
    workspace_id: str,
    segment_type: Optional[SegmentType] = None,
    is_active: bool = True,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get all segments"""
    
    query = select(CustomerSegment).where(
        and_(
            CustomerSegment.workspace_id == workspace_id,
            CustomerSegment.is_active == is_active
        )
    )
    
    if segment_type:
        query = query.where(CustomerSegment.segment_type == segment_type)
    
    result = await db.execute(
        query.order_by(CustomerSegment.member_count.desc())
    )
    segments = result.scalars().all()
    
    return {
        "segments": [
            {
                "id": str(s.id),
                "name": s.name,
                "description": s.description,
                "type": s.segment_type,
                "is_dynamic": s.is_dynamic,
                "ai_discovered": s.ai_discovered,
                "metrics": {
                    "member_count": s.member_count,
                    "total_revenue": s.total_revenue,
                    "avg_ltv": s.avg_ltv,
                    "engagement_rate": s.engagement_rate,
                    "conversion_rate": s.conversion_rate,
                    "churn_rate": s.churn_rate
                },
                "insights": s.ai_insights[:3] if s.ai_insights else [],
                "last_updated": s.last_updated
            }
            for s in segments
        ]
    }


@router.get("/segments/{segment_id}/members")
async def get_segment_members(
    segment_id: str,
    limit: int = Query(50, le=200),
    offset: int = 0,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get segment members"""
    
    result = await db.execute(
        select(UnifiedCustomerProfile)
        .join(SegmentMembership)
        .where(
            and_(
                SegmentMembership.segment_id == segment_id,
                SegmentMembership.is_active == True
            )
        )
        .order_by(SegmentMembership.relevance_score.desc())
        .limit(limit)
        .offset(offset)
    )
    members = result.scalars().all()
    
    # Get segment details
    segment_result = await db.execute(
        select(CustomerSegment).where(CustomerSegment.id == segment_id)
    )
    segment = segment_result.scalar_one_or_none()
    
    if not segment:
        raise HTTPException(status_code=404, detail="Segment not found")
    
    return {
        "segment": {
            "id": str(segment.id),
            "name": segment.name,
            "member_count": segment.member_count
        },
        "members": [
            {
                "id": str(m.id),
                "customer_id": m.customer_id,
                "name": f"{m.first_name or ''} {m.last_name or ''}".strip() or "Anonymous",
                "email": m.email,
                "lifetime_value": m.lifetime_value,
                "engagement_score": m.engagement_score
            }
            for m in members
        ],
        "pagination": {
            "limit": limit,
            "offset": offset,
            "has_more": offset + limit < segment.member_count
        }
    }


# Journey Analytics

@router.get("/journeys")
async def get_customer_journeys(
    workspace_id: str,
    profile_id: Optional[str] = None,
    journey_type: Optional[str] = None,
    status: Optional[str] = None,
    limit: int = Query(50, le=100),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get customer journeys"""
    
    query = select(CustomerJourney).join(UnifiedCustomerProfile).where(
        UnifiedCustomerProfile.workspace_id == workspace_id
    )
    
    if profile_id:
        query = query.where(CustomerJourney.profile_id == profile_id)
    if journey_type:
        query = query.where(CustomerJourney.journey_type == journey_type)
    if status:
        query = query.where(CustomerJourney.journey_status == status)
    
    result = await db.execute(
        query
        .order_by(CustomerJourney.started_at.desc())
        .limit(limit)
    )
    journeys = result.scalars().all()
    
    return {
        "journeys": [
            {
                "id": str(j.id),
                "profile_id": str(j.profile_id),
                "type": j.journey_type,
                "status": j.journey_status,
                "started_at": j.started_at,
                "completed_at": j.completed_at,
                "duration_minutes": j.duration_minutes,
                "steps": {
                    "total": j.total_steps,
                    "completed": j.completed_steps,
                    "current": j.current_step
                },
                "channels_used": j.channels_used,
                "devices_used": j.devices_used,
                "revenue_generated": j.revenue_generated,
                "outcome": j.outcome,
                "success_probability": j.success_probability,
                "friction_points": j.friction_points[:2] if j.friction_points else []
            }
            for j in journeys
        ]
    }


@router.get("/journeys/{journey_id}")
async def get_journey_details(
    journey_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get detailed journey information"""
    
    result = await db.execute(
        select(CustomerJourney).where(CustomerJourney.id == journey_id)
    )
    journey = result.scalar_one_or_none()
    
    if not journey:
        raise HTTPException(status_code=404, detail="Journey not found")
    
    return {
        "journey": {
            "id": str(journey.id),
            "profile_id": str(journey.profile_id),
            "name": journey.journey_name,
            "type": journey.journey_type,
            "status": journey.journey_status,
            "timeline": {
                "started": journey.started_at,
                "completed": journey.completed_at,
                "duration_minutes": journey.duration_minutes
            },
            "progress": {
                "total_steps": journey.total_steps,
                "completed_steps": journey.completed_steps,
                "current_step": journey.current_step
            },
            "touchpoints": journey.touchpoints,
            "channels_used": journey.channels_used,
            "devices_used": journey.devices_used,
            "outcome": {
                "status": journey.outcome,
                "revenue": journey.revenue_generated,
                "success_probability": journey.success_probability
            },
            "insights": {
                "friction_points": journey.friction_points,
                "optimization_suggestions": journey.optimization_suggestions
            },
            "attribution": journey.attribution_data
        }
    }


# Insights

@router.get("/insights")
async def get_customer_insights(
    workspace_id: str,
    profile_id: Optional[str] = None,
    insight_type: Optional[str] = None,
    impact: Optional[str] = None,
    limit: int = Query(50, le=100),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get AI-generated customer insights"""
    
    query = select(CustomerInsight).join(UnifiedCustomerProfile).where(
        and_(
            UnifiedCustomerProfile.workspace_id == workspace_id,
            CustomerInsight.is_active == True
        )
    )
    
    if profile_id:
        query = query.where(CustomerInsight.profile_id == profile_id)
    if insight_type:
        query = query.where(CustomerInsight.insight_type == insight_type)
    if impact:
        query = query.where(CustomerInsight.business_impact == impact)
    
    result = await db.execute(
        query
        .order_by(CustomerInsight.confidence.desc())
        .limit(limit)
    )
    insights = result.scalars().all()
    
    return {
        "insights": [
            {
                "id": str(i.id),
                "profile_id": str(i.profile_id),
                "type": i.insight_type,
                "category": i.insight_category,
                "title": i.title,
                "description": i.description,
                "impact": i.business_impact,
                "revenue_impact": i.revenue_impact,
                "confidence": i.confidence,
                "recommended_actions": i.recommended_actions,
                "action_taken": i.action_taken,
                "generated_at": i.generated_at,
                "expires_at": i.expires_at
            }
            for i in insights
        ]
    }


@router.post("/insights/{insight_id}/action")
async def mark_insight_actioned(
    insight_id: str,
    action_result: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Mark insight as actioned"""
    
    result = await db.execute(
        select(CustomerInsight).where(CustomerInsight.id == insight_id)
    )
    insight = result.scalar_one_or_none()
    
    if not insight:
        raise HTTPException(status_code=404, detail="Insight not found")
    
    insight.action_taken = True
    insight.action_result = action_result
    
    await db.commit()
    
    return {"message": "Insight marked as actioned"}


# Data Sources

@router.post("/data-sources")
async def create_data_source(
    workspace_id: str,
    request: DataSourceCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Configure new data source"""
    
    data_source = DataSource(
        workspace_id=workspace_id,
        name=request.name,
        source_type=request.source_type,
        connection_type=request.connection_type,
        config=request.config,  # Should be encrypted
        mapping_rules=request.mapping_rules,
        sync_frequency=request.sync_frequency,
        is_active=True
    )
    
    db.add(data_source)
    await db.commit()
    
    return {
        "source_id": str(data_source.id),
        "name": data_source.name,
        "type": data_source.source_type,
        "status": "active",
        "message": "Data source configured successfully"
    }


@router.get("/data-sources")
async def get_data_sources(
    workspace_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get all data sources"""
    
    result = await db.execute(
        select(DataSource).where(DataSource.workspace_id == workspace_id)
    )
    sources = result.scalars().all()
    
    return {
        "sources": [
            {
                "id": str(s.id),
                "name": s.name,
                "type": s.source_type,
                "connection_type": s.connection_type,
                "sync_frequency": s.sync_frequency,
                "status": {
                    "is_active": s.is_active,
                    "is_healthy": s.is_healthy,
                    "last_sync": s.last_sync_at,
                    "next_sync": s.next_sync_at,
                    "records_synced": s.records_synced,
                    "sync_errors": s.sync_errors
                },
                "data_quality_score": s.data_quality_score,
                "created_at": s.created_at
            }
            for s in sources
        ]
    }


# Privacy Management

@router.post("/privacy/request")
async def submit_privacy_request(
    workspace_id: str,
    request: PrivacyRequest,
    db: AsyncSession = Depends(get_db)
):
    """Submit GDPR/CCPA privacy request"""
    
    service = CustomerDataPlatformService()
    
    request_data = request.dict()
    request_data['workspace_id'] = workspace_id
    
    privacy_request = await service.handle_privacy_request(
        request_data=request_data,
        db=db
    )
    
    return {
        "request_id": str(privacy_request.id),
        "type": privacy_request.request_type,
        "status": privacy_request.status,
        "message": f"Privacy {privacy_request.request_type} request submitted successfully"
    }


@router.get("/privacy/requests")
async def get_privacy_requests(
    workspace_id: str,
    status: Optional[str] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get privacy requests"""
    
    query = select(DataPrivacyRequest).join(UnifiedCustomerProfile).where(
        UnifiedCustomerProfile.workspace_id == workspace_id
    )
    
    if status:
        query = query.where(DataPrivacyRequest.status == status)
    
    result = await db.execute(
        query.order_by(DataPrivacyRequest.requested_at.desc())
    )
    requests = result.scalars().all()
    
    return {
        "requests": [
            {
                "id": str(r.id),
                "profile_id": str(r.profile_id),
                "type": r.request_type,
                "source": r.request_source,
                "requestor_email": r.requestor_email,
                "status": r.status,
                "requested_at": r.requested_at,
                "processed_at": r.processed_at,
                "processed_by": r.processed_by
            }
            for r in requests
        ]
    }


# Analytics

@router.get("/analytics/overview")
async def get_cdp_analytics(
    workspace_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get CDP analytics overview"""
    
    # Get profile counts
    total_profiles = await db.execute(
        select(func.count()).select_from(UnifiedCustomerProfile).where(
            UnifiedCustomerProfile.workspace_id == workspace_id
        )
    )
    
    # Get high-value profiles
    high_value_profiles = await db.execute(
        select(func.count()).select_from(UnifiedCustomerProfile).where(
            and_(
                UnifiedCustomerProfile.workspace_id == workspace_id,
                UnifiedCustomerProfile.lifetime_value > 1000
            )
        )
    )
    
    # Get event counts
    total_events = await db.execute(
        select(func.count()).select_from(CustomerEvent).join(UnifiedCustomerProfile).where(
            UnifiedCustomerProfile.workspace_id == workspace_id
        )
    )
    
    # Get segment stats
    total_segments = await db.execute(
        select(func.count()).select_from(CustomerSegment).where(
            CustomerSegment.workspace_id == workspace_id
        )
    )
    
    # Get average scores
    avg_scores = await db.execute(
        select(
            func.avg(UnifiedCustomerProfile.engagement_score),
            func.avg(UnifiedCustomerProfile.lifetime_value),
            func.avg(UnifiedCustomerProfile.data_completeness)
        ).where(UnifiedCustomerProfile.workspace_id == workspace_id)
    )
    avg_engagement, avg_ltv, avg_completeness = avg_scores.one()
    
    return {
        "overview": {
            "total_profiles": total_profiles.scalar() or 0,
            "high_value_profiles": high_value_profiles.scalar() or 0,
            "total_events": total_events.scalar() or 0,
            "total_segments": total_segments.scalar() or 0
        },
        "averages": {
            "engagement_score": avg_engagement or 0,
            "lifetime_value": avg_ltv or 0,
            "data_completeness": avg_completeness or 0
        },
        "data_quality": {
            "profiles_with_email": await db.execute(
                select(func.count()).select_from(UnifiedCustomerProfile).where(
                    and_(
                        UnifiedCustomerProfile.workspace_id == workspace_id,
                        UnifiedCustomerProfile.email.isnot(None)
                    )
                )
            ).scalar() or 0,
            "profiles_with_phone": await db.execute(
                select(func.count()).select_from(UnifiedCustomerProfile).where(
                    and_(
                        UnifiedCustomerProfile.workspace_id == workspace_id,
                        UnifiedCustomerProfile.phone.isnot(None)
                    )
                )
            ).scalar() or 0
        }
    }


# Helper functions

async def process_high_value_event(
    event_id: str,
    db: AsyncSession
):
    """Process high-value event in background"""
    
    # Get event and profile
    result = await db.execute(
        select(CustomerEvent).where(CustomerEvent.id == event_id)
    )
    event = result.scalar_one_or_none()
    
    if not event:
        return
    
    # Trigger real-time actions based on event
    # - Send to sales team if high intent
    # - Flag for fraud review if anomaly
    # - Update segment memberships
    # - Generate immediate insights
    
    logger.info(f"Processed high-value event {event_id}")