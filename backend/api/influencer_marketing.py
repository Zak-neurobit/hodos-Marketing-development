"""
Influencer Marketing API Endpoints
Revolutionary influencer management that exceeds all competitors
"""

from typing import List, Optional, Dict, Any
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query, BackgroundTasks, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, func
from pydantic import BaseModel, Field
import uuid

from core.database import get_db
from core.security import get_current_active_user
from models import User, Workspace, BusinessProfile
from services.influencer_service import InfluencerService
from models.influencer_marketing import (
    Influencer, InfluencerCampaign, InfluencerCampaignParticipant,
    InfluencerContent, InfluencerConversation, InfluencerContract,
    InfluencerStatus, Platform, ContentStatus, CampaignType
)

router = APIRouter()


# Request/Response Models

class InfluencerDiscovery(BaseModel):
    """Discover influencers request"""
    campaign_goals: List[str] = Field(..., description="Campaign objectives")
    target_audience: Dict[str, Any] = Field(..., description="Target audience demographics")
    platforms: List[Platform]
    budget_range: Dict[str, float] = Field(..., description="Min and max budget")
    follower_range: Optional[Dict[str, int]] = None
    engagement_rate_min: Optional[float] = None
    content_categories: Optional[List[str]] = None
    locations: Optional[List[str]] = None


class InfluencerImport(BaseModel):
    """Import influencer profile"""
    username: str
    platform: Platform
    full_name: Optional[str] = None
    email: Optional[str] = None
    followers: Optional[int] = None
    engagement_rate: Optional[float] = None


class CampaignCreate(BaseModel):
    """Create influencer campaign"""
    name: str
    description: Optional[str] = None
    campaign_type: CampaignType = CampaignType.SPONSORED_POST
    objectives: List[str]
    target_audience: Dict[str, Any]
    platforms: List[Platform]
    budget: float
    start_date: datetime
    end_date: datetime
    content_requirements: Optional[str] = None


class OutreachMessage(BaseModel):
    """Influencer outreach request"""
    influencer_id: str
    campaign_id: str
    personalized: bool = True
    tone: str = "professional_friendly"


class ContentReview(BaseModel):
    """Content review request"""
    action: str = Field(..., description="approve, request_revision, reject")
    notes: Optional[str] = None
    revision_requests: Optional[List[str]] = None


class NegotiationResponse(BaseModel):
    """Response to influencer negotiation"""
    their_rate: float
    their_deliverables: List[Dict[str, Any]]
    additional_terms: Optional[str] = None


class ContractTerms(BaseModel):
    """Contract terms agreement"""
    compensation: float
    compensation_type: str = "fixed"  # fixed, performance, hybrid
    deliverables: List[Dict[str, Any]]
    usage_rights: Dict[str, Any]
    exclusivity_period: Optional[int] = None  # days


# Discovery & Vetting

@router.post("/discover")
async def discover_influencers(
    workspace_id: str,
    request: InfluencerDiscovery,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """AI-powered influencer discovery"""
    
    # Get business profile
    result = await db.execute(
        select(BusinessProfile).where(BusinessProfile.workspace_id == workspace_id)
    )
    profile = result.scalar_one_or_none()
    
    if not profile:
        # Fallback to workspace
        ws_result = await db.execute(
            select(Workspace).where(Workspace.id == workspace_id)
        )
        workspace = ws_result.scalar_one_or_none()
        business_profile = {
            "name": workspace.name if workspace else "Unknown",
            "industry": "general"
        }
    else:
        business_profile = {
            "name": profile.business_name,
            "industry": profile.industry,
            "values": profile.brand_values or []
        }
    
    service = InfluencerService()
    
    discovery_results = await service.discover_influencers(
        business_profile=business_profile,
        campaign_goals=request.campaign_goals,
        target_audience=request.target_audience,
        platforms=request.platforms,
        budget_range=request.budget_range
    )
    
    return {
        "discovery_criteria": discovery_results,
        "search_parameters": {
            "hashtags": discovery_results.get("search_keywords", {}).get("hashtags", []),
            "keywords": discovery_results.get("search_keywords", {}).get("bio_keywords", []),
            "content_themes": discovery_results.get("search_keywords", {}).get("content_themes", [])
        },
        "recommended_tiers": discovery_results.get("roi_predictions", {}),
        "competitor_insights": discovery_results.get("competitor_influencers", []),
        "next_steps": [
            "Review discovery criteria",
            "Import influencer profiles",
            "Run AI vetting on candidates",
            "Create outreach campaign"
        ]
    }


@router.post("/import")
async def import_influencer(
    workspace_id: str,
    influencers: List[InfluencerImport],
    auto_vet: bool = True,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Import and vet influencer profiles"""
    
    imported = []
    
    for inf_data in influencers:
        # Check if already exists
        result = await db.execute(
            select(Influencer).where(
                and_(
                    Influencer.workspace_id == workspace_id,
                    Influencer.username == inf_data.username,
                    Influencer.primary_platform == inf_data.platform.value
                )
            )
        )
        existing = result.scalar_one_or_none()
        
        if existing:
            imported.append({
                "username": inf_data.username,
                "status": "already_exists",
                "id": str(existing.id)
            })
            continue
        
        # Create new influencer
        influencer = Influencer(
            workspace_id=workspace_id,
            username=inf_data.username,
            full_name=inf_data.full_name or inf_data.username,
            primary_platform=inf_data.platform.value,
            platforms={
                inf_data.platform.value: {
                    "handle": inf_data.username,
                    "followers": inf_data.followers or 0,
                    "engagement_rate": inf_data.engagement_rate or 0
                }
            },
            total_reach=inf_data.followers or 0,
            avg_engagement_rate=inf_data.engagement_rate or 0,
            status=InfluencerStatus.DISCOVERED
        )
        
        db.add(influencer)
        await db.flush()
        
        imported.append({
            "username": inf_data.username,
            "status": "imported",
            "id": str(influencer.id)
        })
        
        # Queue for vetting if requested
        if auto_vet:
            background_tasks.add_task(
                vet_influencer_background,
                str(influencer.id),
                workspace_id,
                db
            )
    
    await db.commit()
    
    return {
        "imported_count": len([i for i in imported if i["status"] == "imported"]),
        "already_exists_count": len([i for i in imported if i["status"] == "already_exists"]),
        "influencers": imported,
        "auto_vetting": auto_vet,
        "message": f"Successfully imported {len([i for i in imported if i['status'] == 'imported'])} influencers"
    }


@router.post("/influencers/{influencer_id}/vet")
async def vet_influencer(
    influencer_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Deep AI vetting of influencer"""
    
    # Get influencer
    result = await db.execute(
        select(Influencer).where(Influencer.id == influencer_id)
    )
    influencer = result.scalar_one_or_none()
    
    if not influencer:
        raise HTTPException(status_code=404, detail="Influencer not found")
    
    # Get business profile
    bp_result = await db.execute(
        select(BusinessProfile).where(BusinessProfile.workspace_id == influencer.workspace_id)
    )
    profile = bp_result.scalar_one_or_none()
    
    service = InfluencerService()
    
    # Prepare influencer data for vetting
    influencer_data = {
        "username": influencer.username,
        "followers": influencer.total_reach,
        "engagement_rate": influencer.avg_engagement_rate,
        "content_categories": influencer.content_categories,
        "platforms": influencer.platforms,
        "past_brand_partnerships": influencer.past_brand_partnerships
    }
    
    business_profile = {
        "name": profile.business_name if profile else "Unknown",
        "industry": profile.industry if profile else "general",
        "values": profile.brand_values if profile else [],
        "target_market": profile.target_market if profile else ""
    }
    
    vetting_results = await service.vet_influencer(
        influencer_data=influencer_data,
        business_profile=business_profile
    )
    
    # Update influencer with vetting scores
    influencer.ai_quality_score = vetting_results["overall_score"]
    influencer.brand_safety_score = 100 - vetting_results["risk_assessment"].get("risk_score", 0)
    influencer.audience_quality_score = vetting_results["audience_quality_score"]
    influencer.authenticity_score = vetting_results["authenticity_score"]
    influencer.fake_follower_percentage = vetting_results.get("fake_follower_percentage", 0)
    influencer.predicted_roi = vetting_results.get("predicted_roi", 0)
    influencer.likelihood_to_collaborate = vetting_results.get("likelihood_to_collaborate", 0)
    influencer.status = InfluencerStatus.VETTED
    
    await db.commit()
    
    return {
        "influencer_id": influencer_id,
        "vetting_results": vetting_results,
        "recommendation": vetting_results["recommendations"][0] if vetting_results["recommendations"] else "Review manually",
        "next_steps": [
            "Review vetting results",
            "Add to campaign if approved",
            "Send outreach message",
            "Track in CRM"
        ]
    }


@router.get("/influencers")
async def get_influencers(
    workspace_id: str,
    status: Optional[InfluencerStatus] = None,
    platform: Optional[Platform] = None,
    min_followers: Optional[int] = None,
    min_engagement: Optional[float] = None,
    limit: int = Query(50, le=100),
    offset: int = Query(0),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get influencer database with filters"""
    
    query = select(Influencer).where(Influencer.workspace_id == workspace_id)
    
    if status:
        query = query.where(Influencer.status == status)
    if platform:
        query = query.where(Influencer.primary_platform == platform.value)
    if min_followers:
        query = query.where(Influencer.total_reach >= min_followers)
    if min_engagement:
        query = query.where(Influencer.avg_engagement_rate >= min_engagement)
    
    # Order by quality score
    query = query.order_by(Influencer.ai_quality_score.desc())
    
    # Execute with pagination
    result = await db.execute(query.limit(limit).offset(offset))
    influencers = result.scalars().all()
    
    # Get total count
    count_result = await db.execute(
        select(func.count()).select_from(query.alias())
    )
    total_count = count_result.scalar()
    
    return {
        "influencers": [
            {
                "id": str(i.id),
                "full_name": i.full_name,
                "username": i.username,
                "primary_platform": i.primary_platform,
                "total_reach": i.total_reach,
                "engagement_rate": i.avg_engagement_rate,
                "quality_score": i.ai_quality_score,
                "brand_safety_score": i.brand_safety_score,
                "predicted_roi": i.predicted_roi,
                "status": i.status,
                "tags": i.tags
            }
            for i in influencers
        ],
        "total": total_count,
        "stats": {
            "vetted": len([i for i in influencers if i.status == InfluencerStatus.VETTED]),
            "active": len([i for i in influencers if i.status == InfluencerStatus.ACTIVE]),
            "avg_quality_score": sum(i.ai_quality_score for i in influencers) / len(influencers) if influencers else 0
        }
    }


# Campaign Management

@router.post("/campaigns")
async def create_campaign(
    workspace_id: str,
    request: CampaignCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Create AI-optimized influencer campaign"""
    
    service = InfluencerService()
    
    campaign = await service.create_campaign(
        workspace_id=workspace_id,
        campaign_data=request.dict(),
        db=db
    )
    
    return {
        "campaign_id": str(campaign.id),
        "name": campaign.name,
        "ai_recommendations": campaign.ai_recommended_influencers,
        "predicted_performance": campaign.predicted_performance,
        "content_guidelines": campaign.content_guidelines,
        "hashtags": campaign.hashtags,
        "next_steps": [
            "Add influencers to campaign",
            "Send outreach messages",
            "Set up content calendar",
            "Configure tracking"
        ]
    }


@router.get("/campaigns")
async def get_campaigns(
    workspace_id: str,
    status: Optional[str] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get all influencer campaigns"""
    
    query = select(InfluencerCampaign).where(InfluencerCampaign.workspace_id == workspace_id)
    
    if status:
        query = query.where(InfluencerCampaign.status == status)
    
    result = await db.execute(query.order_by(InfluencerCampaign.created_at.desc()))
    campaigns = result.scalars().all()
    
    return {
        "campaigns": [
            {
                "id": str(c.id),
                "name": c.name,
                "campaign_type": c.campaign_type,
                "platforms": c.target_platforms,
                "budget": c.total_budget,
                "spent": c.spent_budget,
                "start_date": c.start_date,
                "end_date": c.end_date,
                "status": c.status,
                "performance": {
                    "reach": c.total_reach,
                    "engagement": c.total_engagement,
                    "conversions": c.total_conversions,
                    "roi": c.actual_roi
                }
            }
            for c in campaigns
        ],
        "total": len(campaigns),
        "total_budget": sum(c.total_budget for c in campaigns),
        "total_spent": sum(c.spent_budget for c in campaigns)
    }


@router.post("/campaigns/{campaign_id}/influencers")
async def add_influencers_to_campaign(
    campaign_id: str,
    influencer_ids: List[str],
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Add influencers to campaign"""
    
    added = []
    
    for influencer_id in influencer_ids:
        # Check if already participant
        result = await db.execute(
            select(InfluencerCampaignParticipant).where(
                and_(
                    InfluencerCampaignParticipant.campaign_id == campaign_id,
                    InfluencerCampaignParticipant.influencer_id == influencer_id
                )
            )
        )
        
        if result.scalar_one_or_none():
            continue
        
        # Add participant
        participant = InfluencerCampaignParticipant(
            campaign_id=campaign_id,
            influencer_id=influencer_id,
            status="invited",
            invited_at=datetime.utcnow()
        )
        
        db.add(participant)
        added.append(influencer_id)
    
    await db.commit()
    
    return {
        "added_count": len(added),
        "influencer_ids": added,
        "message": f"Added {len(added)} influencers to campaign"
    }


# Outreach & Communication

@router.post("/outreach/generate")
async def generate_outreach(
    request: OutreachMessage,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Generate personalized outreach message"""
    
    # Get influencer and campaign
    inf_result = await db.execute(
        select(Influencer).where(Influencer.id == request.influencer_id)
    )
    influencer = inf_result.scalar_one_or_none()
    
    camp_result = await db.execute(
        select(InfluencerCampaign).where(InfluencerCampaign.id == request.campaign_id)
    )
    campaign = camp_result.scalar_one_or_none()
    
    if not influencer or not campaign:
        raise HTTPException(status_code=404, detail="Influencer or campaign not found")
    
    service = InfluencerService()
    
    outreach = await service.generate_outreach_message(
        influencer=influencer,
        campaign=campaign,
        personalized=request.personalized
    )
    
    # Save to conversation
    conversation = InfluencerConversation(
        influencer_id=request.influencer_id,
        workspace_id=influencer.workspace_id,
        channel="email",
        subject=f"Partnership Opportunity with {campaign.name}",
        messages=[{
            "from": "brand",
            "content": outreach.get("message", ""),
            "timestamp": datetime.utcnow().isoformat()
        }],
        ai_suggested_responses=outreach.get("follow_up_templates", []),
        status="open"
    )
    
    db.add(conversation)
    await db.commit()
    
    return {
        "conversation_id": str(conversation.id),
        "message": outreach.get("message", ""),
        "personalization_elements": outreach.get("personalization_elements", []),
        "best_send_time": outreach.get("best_time_to_send", "10 AM their timezone"),
        "follow_up_strategy": outreach.get("follow_up_strategy", {}),
        "negotiation_points": outreach.get("negotiation_talking_points", [])
    }


@router.post("/campaigns/{campaign_id}/influencers/{influencer_id}/negotiate")
async def handle_negotiation(
    campaign_id: str,
    influencer_id: str,
    request: NegotiationResponse,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """AI-powered negotiation assistance"""
    
    # Get campaign for budget context
    result = await db.execute(
        select(InfluencerCampaign).where(InfluencerCampaign.id == campaign_id)
    )
    campaign = result.scalar_one_or_none()
    
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    
    service = InfluencerService()
    
    negotiation = await service.handle_negotiation(
        influencer_id=influencer_id,
        their_offer={
            "rate": request.their_rate,
            "deliverables": request.their_deliverables,
            "terms": request.additional_terms
        },
        campaign_budget=campaign.total_budget,
        db=db
    )
    
    return negotiation


# Content Management

@router.get("/content")
async def get_content(
    workspace_id: str,
    campaign_id: Optional[str] = None,
    status: Optional[ContentStatus] = None,
    platform: Optional[Platform] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get influencer content with filters"""
    
    query = select(InfluencerContent).join(
        InfluencerCampaign,
        InfluencerContent.campaign_id == InfluencerCampaign.id
    ).where(InfluencerCampaign.workspace_id == workspace_id)
    
    if campaign_id:
        query = query.where(InfluencerContent.campaign_id == campaign_id)
    if status:
        query = query.where(InfluencerContent.status == status)
    if platform:
        query = query.where(InfluencerContent.platform == platform.value)
    
    result = await db.execute(query.order_by(InfluencerContent.created_at.desc()))
    content_items = result.scalars().all()
    
    return {
        "content": [
            {
                "id": str(c.id),
                "campaign_id": str(c.campaign_id),
                "influencer_id": str(c.influencer_id),
                "platform": c.platform,
                "content_type": c.content_type,
                "status": c.status,
                "content_url": c.content_url,
                "caption": c.caption[:100] + "..." if c.caption and len(c.caption) > 100 else c.caption,
                "performance": {
                    "views": c.views,
                    "likes": c.likes,
                    "comments": c.comments,
                    "shares": c.shares,
                    "engagement_rate": c.engagement_rate
                },
                "ai_scores": {
                    "quality": c.ai_quality_score,
                    "brand_alignment": c.brand_alignment_score
                },
                "submitted_at": c.submitted_at,
                "published_at": c.published_at
            }
            for c in content_items
        ],
        "total": len(content_items),
        "pending_review": len([c for c in content_items if c.status == ContentStatus.SUBMITTED])
    }


@router.post("/content/{content_id}/review")
async def review_content(
    content_id: str,
    request: ContentReview,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Review and approve/reject content"""
    
    service = InfluencerService()
    
    # Get AI review first
    ai_review = await service.review_content(
        content_id=content_id,
        db=db
    )
    
    # Get content
    result = await db.execute(
        select(InfluencerContent).where(InfluencerContent.id == content_id)
    )
    content = result.scalar_one_or_none()
    
    if not content:
        raise HTTPException(status_code=404, detail="Content not found")
    
    # Update based on action
    if request.action == "approve":
        content.status = ContentStatus.APPROVED
        content.approved_at = datetime.utcnow()
        content.approved_by = current_user.id
    elif request.action == "request_revision":
        content.status = ContentStatus.REVISION_REQUESTED
        content.revision_notes = request.notes or "\n".join(request.revision_requests or [])
    elif request.action == "reject":
        content.status = ContentStatus.DRAFT
        content.revision_notes = request.notes
    
    await db.commit()
    
    return {
        "content_id": content_id,
        "status": content.status,
        "ai_review": ai_review,
        "action_taken": request.action,
        "next_steps": {
            "approve": ["Content will be published", "Track performance"],
            "request_revision": ["Influencer notified", "Await resubmission"],
            "reject": ["Content rejected", "Discuss with influencer"]
        }[request.action]
    }


# Analytics

@router.get("/campaigns/{campaign_id}/analytics")
async def get_campaign_analytics(
    campaign_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get comprehensive campaign analytics"""
    
    service = InfluencerService()
    
    analytics = await service.analyze_campaign_performance(
        campaign_id=campaign_id,
        db=db
    )
    
    return analytics


@router.get("/analytics/benchmarks")
async def get_industry_benchmarks(
    industry: str = Query("general"),
    platform: Optional[Platform] = None,
    current_user: User = Depends(get_current_active_user)
):
    """Get industry benchmarks for influencer marketing"""
    
    benchmarks = {
        "general": {
            "engagement_rates": {
                "nano": {"avg": 7.5, "good": 10, "excellent": 15},
                "micro": {"avg": 4.8, "good": 7, "excellent": 10},
                "macro": {"avg": 2.5, "good": 4, "excellent": 6},
                "mega": {"avg": 1.5, "good": 2.5, "excellent": 4}
            },
            "roi_multiples": {
                "nano": 4.5,
                "micro": 3.8,
                "macro": 2.5,
                "mega": 1.8
            },
            "cost_per_engagement": {
                "instagram": 0.25,
                "tiktok": 0.15,
                "youtube": 0.45,
                "twitter": 0.35
            }
        },
        "fashion": {
            "engagement_rates": {
                "nano": {"avg": 8.2, "good": 12, "excellent": 18},
                "micro": {"avg": 5.5, "good": 8, "excellent": 12},
                "macro": {"avg": 3.2, "good": 5, "excellent": 7},
                "mega": {"avg": 2.1, "good": 3.5, "excellent": 5}
            },
            "roi_multiples": {
                "nano": 5.2,
                "micro": 4.5,
                "macro": 3.2,
                "mega": 2.5
            }
        }
    }
    
    industry_data = benchmarks.get(industry, benchmarks["general"])
    
    return {
        "industry": industry,
        "benchmarks": industry_data,
        "platform_specific": {
            "instagram": {
                "best_content_types": ["Reels", "Stories", "Carousel posts"],
                "optimal_posting_times": ["11 AM - 1 PM", "7 PM - 9 PM"],
                "hashtag_count": "5-10 relevant tags"
            },
            "tiktok": {
                "best_content_types": ["Trending sounds", "Challenges", "Educational"],
                "optimal_posting_times": ["6 AM - 9 AM", "7 PM - 11 PM"],
                "hashtag_count": "3-5 trending tags"
            }
        } if not platform else industry_data,
        "insights": [
            "Nano influencers typically deliver highest ROI",
            "Engagement rates vary significantly by industry",
            "Video content outperforms static posts by 2x",
            "Authenticity drives 3x better conversion"
        ]
    }


# Contract Management

@router.post("/contracts/generate")
async def generate_contract(
    influencer_id: str,
    campaign_id: str,
    terms: ContractTerms,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Generate influencer contract"""
    
    service = InfluencerService()
    
    contract = await service.generate_contract(
        influencer_id=influencer_id,
        campaign_id=campaign_id,
        agreed_terms=terms.dict(),
        db=db
    )
    
    return {
        "contract_id": str(contract.id),
        "status": contract.status,
        "title": contract.title,
        "compensation": contract.compensation_amount,
        "deliverables": contract.deliverables,
        "next_steps": [
            "Review contract terms",
            "Send for signature",
            "Track execution",
            "Process payments"
        ]
    }


# Helper function for background vetting
async def vet_influencer_background(
    influencer_id: str,
    workspace_id: str,
    db: AsyncSession
):
    """Background task to vet influencer"""
    try:
        # Would implement full vetting logic here
        pass
    except Exception as e:
        logger.error(f"Error vetting influencer {influencer_id}: {str(e)}")