"""
Competitor Analysis API Endpoints
Revolutionary competitive intelligence that exceeds all existing solutions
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
from services.competitor_analysis_service import CompetitorAnalysisService
from models.competitor_analysis import (
    Competitor, CompetitorProduct, CompetitorCampaign,
    CompetitorContent, CompetitorRanking, CompetitorAlert,
    CompetitorSnapshot, MarketIntelligence, CompetitiveBenchmark,
    CompetitorStatus, MonitoringFrequency, DataSource, AlertType
)

router = APIRouter()


# Request/Response Models

class CompetitorAdd(BaseModel):
    """Add competitor request"""
    name: str
    domain: str
    description: Optional[str] = None
    industry: Optional[str] = None
    frequency: MonitoringFrequency = MonitoringFrequency.DAILY
    data_sources: List[str] = ["website", "social_media", "ads"]


class CompetitorUpdate(BaseModel):
    """Update competitor request"""
    status: Optional[CompetitorStatus] = None
    monitoring_frequency: Optional[MonitoringFrequency] = None
    data_sources: Optional[List[str]] = None


class BenchmarkCreate(BaseModel):
    """Create benchmark request"""
    name: str
    category: str  # pricing, features, performance, marketing, etc.


class AlertFilter(BaseModel):
    """Filter alerts"""
    competitor_id: Optional[str] = None
    alert_type: Optional[AlertType] = None
    severity: Optional[str] = None
    is_read: Optional[bool] = None
    days_back: int = 7


# Competitor Management

@router.post("/competitors")
async def add_competitor(
    workspace_id: str,
    request: CompetitorAdd,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Add and analyze a new competitor"""
    
    # Check if competitor already exists
    existing = await db.execute(
        select(Competitor).where(
            and_(
                Competitor.workspace_id == workspace_id,
                Competitor.domain == request.domain
            )
        )
    )
    
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=400,
            detail="Competitor with this domain already exists"
        )
    
    service = CompetitorAnalysisService()
    
    competitor = await service.add_competitor(
        workspace_id=workspace_id,
        competitor_data=request.dict(),
        db=db
    )
    
    # Schedule initial deep analysis
    background_tasks.add_task(
        perform_deep_analysis,
        competitor.id,
        db
    )
    
    return {
        "competitor_id": str(competitor.id),
        "name": competitor.name,
        "domain": competitor.domain,
        "threat_level": competitor.threat_level,
        "market_position": competitor.market_position,
        "message": "Competitor added and initial analysis completed"
    }


@router.get("/competitors")
async def get_competitors(
    workspace_id: str,
    status: Optional[CompetitorStatus] = None,
    min_threat_level: Optional[int] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get all tracked competitors"""
    
    query = select(Competitor).where(Competitor.workspace_id == workspace_id)
    
    if status:
        query = query.where(Competitor.status == status)
    if min_threat_level:
        query = query.where(Competitor.threat_level >= min_threat_level)
    
    result = await db.execute(
        query.order_by(Competitor.threat_level.desc())
    )
    competitors = result.scalars().all()
    
    return {
        "competitors": [
            {
                "id": str(c.id),
                "name": c.name,
                "domain": c.domain,
                "status": c.status,
                "market_position": c.market_position,
                "threat_level": c.threat_level,
                "innovation_score": c.innovation_score,
                "marketing_effectiveness": c.marketing_effectiveness,
                "estimated_market_share": c.estimated_market_share,
                "strengths": c.strengths[:3] if c.strengths else [],
                "weaknesses": c.weaknesses[:3] if c.weaknesses else [],
                "last_analyzed": c.last_analyzed_at
            }
            for c in competitors
        ]
    }


@router.get("/competitors/{competitor_id}")
async def get_competitor_details(
    competitor_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get detailed competitor analysis"""
    
    result = await db.execute(
        select(Competitor).where(Competitor.id == competitor_id)
    )
    competitor = result.scalar_one_or_none()
    
    if not competitor:
        raise HTTPException(status_code=404, detail="Competitor not found")
    
    # Get products
    products_result = await db.execute(
        select(CompetitorProduct)
        .where(CompetitorProduct.competitor_id == competitor_id)
        .order_by(CompetitorProduct.competitive_score.desc())
    )
    products = products_result.scalars().all()
    
    # Get recent campaigns
    campaigns_result = await db.execute(
        select(CompetitorCampaign)
        .where(
            and_(
                CompetitorCampaign.competitor_id == competitor_id,
                CompetitorCampaign.is_active == True
            )
        )
        .order_by(CompetitorCampaign.detected_at.desc())
        .limit(5)
    )
    campaigns = campaigns_result.scalars().all()
    
    # Get recent content
    content_result = await db.execute(
        select(CompetitorContent)
        .where(CompetitorContent.competitor_id == competitor_id)
        .order_by(CompetitorContent.detected_at.desc())
        .limit(10)
    )
    content = content_result.scalars().all()
    
    return {
        "competitor": {
            "id": str(competitor.id),
            "name": competitor.name,
            "domain": competitor.domain,
            "description": competitor.description,
            "company_size": competitor.company_size,
            "founded_year": competitor.founded_year,
            "headquarters": competitor.headquarters,
            "industry": competitor.industry,
            "status": competitor.status,
            "monitoring_frequency": competitor.monitoring_frequency,
            "data_sources": competitor.data_sources,
            "competitive_position": {
                "market_position": competitor.market_position,
                "estimated_revenue": competitor.estimated_revenue,
                "estimated_market_share": competitor.estimated_market_share,
                "threat_level": competitor.threat_level
            },
            "ai_scores": {
                "innovation": competitor.innovation_score,
                "marketing_effectiveness": competitor.marketing_effectiveness,
                "customer_satisfaction": competitor.customer_satisfaction
            },
            "swot_analysis": {
                "strengths": competitor.strengths,
                "weaknesses": competitor.weaknesses,
                "opportunities": competitor.opportunities,
                "threats": competitor.threats
            },
            "metrics": {
                "total_mentions": competitor.total_mentions,
                "sentiment_score": competitor.sentiment_score,
                "share_of_voice": competitor.share_of_voice
            },
            "last_analyzed": competitor.last_analyzed_at
        },
        "products": [
            {
                "id": str(p.id),
                "name": p.name,
                "category": p.category,
                "price": p.price,
                "pricing_model": p.pricing_model,
                "key_features": p.key_features[:5] if p.key_features else [],
                "competitive_score": p.competitive_score,
                "innovation_rating": p.innovation_rating
            }
            for p in products
        ],
        "active_campaigns": [
            {
                "id": str(c.id),
                "name": c.name,
                "type": c.campaign_type,
                "channels": c.channels,
                "effectiveness_score": c.effectiveness_score,
                "detected_at": c.detected_at
            }
            for c in campaigns
        ],
        "recent_content": [
            {
                "id": str(c.id),
                "title": c.title,
                "url": c.url,
                "type": c.content_type,
                "quality_score": c.content_quality_score,
                "seo_score": c.seo_optimization_score,
                "detected_at": c.detected_at
            }
            for c in content
        ]
    }


@router.patch("/competitors/{competitor_id}")
async def update_competitor(
    competitor_id: str,
    request: CompetitorUpdate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Update competitor monitoring settings"""
    
    result = await db.execute(
        select(Competitor).where(Competitor.id == competitor_id)
    )
    competitor = result.scalar_one_or_none()
    
    if not competitor:
        raise HTTPException(status_code=404, detail="Competitor not found")
    
    # Update fields
    update_data = request.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(competitor, field, value)
    
    competitor.updated_at = datetime.utcnow()
    
    await db.commit()
    
    return {
        "competitor_id": str(competitor.id),
        "status": competitor.status,
        "message": "Competitor updated successfully"
    }


@router.delete("/competitors/{competitor_id}")
async def remove_competitor(
    competitor_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Remove competitor from tracking"""
    
    result = await db.execute(
        select(Competitor).where(Competitor.id == competitor_id)
    )
    competitor = result.scalar_one_or_none()
    
    if not competitor:
        raise HTTPException(status_code=404, detail="Competitor not found")
    
    # Archive instead of delete
    competitor.status = CompetitorStatus.ARCHIVED
    
    await db.commit()
    
    return {"message": "Competitor archived successfully"}


# Campaign Detection

@router.post("/competitors/{competitor_id}/detect-campaigns")
async def detect_competitor_campaigns(
    competitor_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Manually trigger campaign detection"""
    
    service = CompetitorAnalysisService()
    
    campaigns = await service.detect_campaigns(
        competitor_id=competitor_id,
        db=db
    )
    
    await db.commit()
    
    return {
        "campaigns_detected": len(campaigns),
        "campaigns": [
            {
                "id": str(c.id),
                "name": c.name,
                "type": c.campaign_type,
                "channels": c.channels,
                "effectiveness_score": c.effectiveness_score,
                "counter_strategy": c.recommended_counter_strategy
            }
            for c in campaigns
        ]
    }


@router.get("/campaigns")
async def get_competitor_campaigns(
    workspace_id: str,
    campaign_type: Optional[str] = None,
    is_active: bool = True,
    limit: int = Query(50, le=100),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get all competitor campaigns"""
    
    query = select(CompetitorCampaign).join(Competitor).where(
        Competitor.workspace_id == workspace_id
    )
    
    if campaign_type:
        query = query.where(CompetitorCampaign.campaign_type == campaign_type)
    if is_active is not None:
        query = query.where(CompetitorCampaign.is_active == is_active)
    
    result = await db.execute(
        query.order_by(CompetitorCampaign.detected_at.desc()).limit(limit)
    )
    campaigns = result.scalars().all()
    
    # Get competitor names
    competitor_ids = list(set(c.competitor_id for c in campaigns))
    competitors_result = await db.execute(
        select(Competitor).where(Competitor.id.in_(competitor_ids))
    )
    competitors_map = {str(c.id): c.name for c in competitors_result.scalars().all()}
    
    return {
        "campaigns": [
            {
                "id": str(c.id),
                "competitor": competitors_map.get(str(c.competitor_id), "Unknown"),
                "name": c.name,
                "type": c.campaign_type,
                "channels": c.channels,
                "is_active": c.is_active,
                "effectiveness_score": c.effectiveness_score,
                "creativity_score": c.creativity_score,
                "estimated_spend": c.estimated_spend,
                "counter_strategy": c.recommended_counter_strategy,
                "detected_at": c.detected_at
            }
            for c in campaigns
        ]
    }


# Content Monitoring

@router.post("/competitors/{competitor_id}/monitor-content")
async def monitor_competitor_content(
    competitor_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Manually trigger content monitoring"""
    
    service = CompetitorAnalysisService()
    
    new_content = await service.monitor_content(
        competitor_id=competitor_id,
        db=db
    )
    
    await db.commit()
    
    return {
        "new_content_found": len(new_content),
        "content": [
            {
                "id": str(c.id),
                "title": c.title,
                "url": c.url,
                "quality_score": c.content_quality_score,
                "seo_score": c.seo_optimization_score,
                "insights": c.key_insights
            }
            for c in new_content
        ]
    }


@router.get("/content")
async def get_competitor_content(
    workspace_id: str,
    content_type: Optional[str] = None,
    min_quality_score: Optional[float] = None,
    days_back: int = Query(30, le=90),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get competitor content analysis"""
    
    since_date = datetime.utcnow() - timedelta(days=days_back)
    
    query = select(CompetitorContent).join(Competitor).where(
        and_(
            Competitor.workspace_id == workspace_id,
            CompetitorContent.detected_at >= since_date
        )
    )
    
    if content_type:
        query = query.where(CompetitorContent.content_type == content_type)
    if min_quality_score:
        query = query.where(CompetitorContent.content_quality_score >= min_quality_score)
    
    result = await db.execute(
        query.order_by(CompetitorContent.content_quality_score.desc())
    )
    content = result.scalars().all()
    
    return {
        "content": [
            {
                "id": str(c.id),
                "title": c.title,
                "url": c.url,
                "type": c.content_type,
                "topic": c.topic,
                "quality_score": c.content_quality_score,
                "seo_score": c.seo_optimization_score,
                "keywords": c.target_keywords,
                "insights": c.key_insights,
                "gaps": c.content_gaps,
                "detected_at": c.detected_at
            }
            for c in content
        ],
        "summary": {
            "total_content": len(content),
            "avg_quality_score": sum(c.content_quality_score for c in content) / len(content) if content else 0,
            "top_topics": list(set(c.topic for c in content if c.topic))[:10]
        }
    }


# Alerts

@router.get("/alerts")
async def get_competitive_alerts(
    workspace_id: str,
    filters: AlertFilter = Depends(),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get competitive intelligence alerts"""
    
    since_date = datetime.utcnow() - timedelta(days=filters.days_back)
    
    query = select(CompetitorAlert).where(
        and_(
            CompetitorAlert.workspace_id == workspace_id,
            CompetitorAlert.created_at >= since_date
        )
    )
    
    if filters.competitor_id:
        query = query.where(CompetitorAlert.competitor_id == filters.competitor_id)
    if filters.alert_type:
        query = query.where(CompetitorAlert.alert_type == filters.alert_type)
    if filters.severity:
        query = query.where(CompetitorAlert.severity == filters.severity)
    if filters.is_read is not None:
        query = query.where(CompetitorAlert.is_read == filters.is_read)
    
    result = await db.execute(
        query.order_by(
            CompetitorAlert.urgency_score.desc(),
            CompetitorAlert.created_at.desc()
        )
    )
    alerts = result.scalars().all()
    
    # Get competitor names
    competitor_ids = list(set(a.competitor_id for a in alerts))
    competitors_result = await db.execute(
        select(Competitor).where(Competitor.id.in_(competitor_ids))
    )
    competitors_map = {str(c.id): c.name for c in competitors_result.scalars().all()}
    
    return {
        "alerts": [
            {
                "id": str(a.id),
                "competitor": competitors_map.get(str(a.competitor_id), "Unknown"),
                "type": a.alert_type,
                "severity": a.severity,
                "title": a.title,
                "description": a.description,
                "business_impact": a.business_impact,
                "recommended_actions": a.recommended_actions,
                "urgency_score": a.urgency_score,
                "is_read": a.is_read,
                "is_actioned": a.is_actioned,
                "created_at": a.created_at
            }
            for a in alerts
        ],
        "summary": {
            "total": len(alerts),
            "unread": len([a for a in alerts if not a.is_read]),
            "critical": len([a for a in alerts if a.severity == "critical"]),
            "high_urgency": len([a for a in alerts if a.urgency_score > 75])
        }
    }


@router.post("/alerts/{alert_id}/mark-read")
async def mark_alert_read(
    alert_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Mark alert as read"""
    
    result = await db.execute(
        select(CompetitorAlert).where(CompetitorAlert.id == alert_id)
    )
    alert = result.scalar_one_or_none()
    
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    
    alert.is_read = True
    alert.read_at = datetime.utcnow()
    
    await db.commit()
    
    return {"message": "Alert marked as read"}


@router.post("/alerts/{alert_id}/action-taken")
async def mark_alert_actioned(
    alert_id: str,
    action_taken: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Mark alert as actioned"""
    
    result = await db.execute(
        select(CompetitorAlert).where(CompetitorAlert.id == alert_id)
    )
    alert = result.scalar_one_or_none()
    
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    
    alert.is_actioned = True
    alert.action_taken = action_taken
    alert.actioned_at = datetime.utcnow()
    
    await db.commit()
    
    return {"message": "Alert marked as actioned"}


# Market Intelligence

@router.post("/market-intelligence/generate")
async def generate_market_intelligence(
    workspace_id: str,
    industry: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Generate comprehensive market intelligence report"""
    
    service = CompetitorAnalysisService()
    
    intelligence = await service.generate_market_intelligence(
        workspace_id=workspace_id,
        industry=industry,
        db=db
    )
    
    return {
        "intelligence_id": str(intelligence.id),
        "industry": intelligence.industry,
        "market_size": intelligence.market_size,
        "growth_rate": intelligence.growth_rate,
        "market_leaders": intelligence.market_leaders,
        "trending_topics": intelligence.trending_topics,
        "emerging_technologies": intelligence.emerging_technologies,
        "market_opportunities": intelligence.market_opportunities,
        "threat_assessment": intelligence.threat_assessment,
        "strategic_priorities": intelligence.strategic_priorities,
        "disruption_probability": intelligence.disruption_probability,
        "recommended_positioning": intelligence.recommended_positioning,
        "valid_until": intelligence.valid_until
    }


@router.get("/market-intelligence/latest")
async def get_latest_market_intelligence(
    workspace_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get latest market intelligence report"""
    
    result = await db.execute(
        select(MarketIntelligence)
        .where(
            and_(
                MarketIntelligence.workspace_id == workspace_id,
                MarketIntelligence.valid_until > datetime.utcnow()
            )
        )
        .order_by(MarketIntelligence.generated_at.desc())
    )
    intelligence = result.scalar_one_or_none()
    
    if not intelligence:
        return {"message": "No current market intelligence available. Generate a new report."}
    
    return {
        "intelligence": {
            "id": str(intelligence.id),
            "industry": intelligence.industry,
            "generated_at": intelligence.generated_at,
            "valid_until": intelligence.valid_until,
            "market_overview": {
                "size": intelligence.market_size,
                "growth_rate": intelligence.growth_rate,
                "leaders": intelligence.market_leaders,
                "share_distribution": intelligence.market_share_distribution
            },
            "trends": {
                "topics": intelligence.trending_topics,
                "technologies": intelligence.emerging_technologies,
                "regulations": intelligence.changing_regulations
            },
            "customer_insights": {
                "behavior_trends": intelligence.buyer_behavior_trends,
                "unmet_needs": intelligence.unmet_needs,
                "satisfaction_drivers": intelligence.satisfaction_drivers
            },
            "strategic_recommendations": {
                "opportunities": intelligence.market_opportunities,
                "threats": intelligence.threat_assessment,
                "priorities": intelligence.strategic_priorities,
                "positioning": intelligence.recommended_positioning
            },
            "predictions": {
                "market_forecast": intelligence.market_forecast,
                "disruption_probability": intelligence.disruption_probability
            }
        }
    }


# Benchmarking

@router.post("/benchmarks")
async def create_competitive_benchmark(
    workspace_id: str,
    request: BenchmarkCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Create competitive benchmark analysis"""
    
    service = CompetitorAnalysisService()
    
    benchmark = await service.create_benchmark(
        workspace_id=workspace_id,
        benchmark_data=request.dict(),
        db=db
    )
    
    return {
        "benchmark_id": str(benchmark.id),
        "name": benchmark.name,
        "category": benchmark.category,
        "scores": {
            "our_score": benchmark.our_score,
            "industry_average": benchmark.industry_average,
            "leader_score": benchmark.leader_score
        },
        "gaps_identified": benchmark.gaps_identified,
        "competitive_advantages": benchmark.competitive_advantages,
        "priority_level": benchmark.priority_level,
        "estimated_impact": benchmark.estimated_impact
    }


@router.get("/benchmarks")
async def get_competitive_benchmarks(
    workspace_id: str,
    category: Optional[str] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get all competitive benchmarks"""
    
    query = select(CompetitiveBenchmark).where(
        CompetitiveBenchmark.workspace_id == workspace_id
    )
    
    if category:
        query = query.where(CompetitiveBenchmark.category == category)
    
    result = await db.execute(
        query.order_by(CompetitiveBenchmark.created_at.desc())
    )
    benchmarks = result.scalars().all()
    
    return {
        "benchmarks": [
            {
                "id": str(b.id),
                "name": b.name,
                "category": b.category,
                "our_score": b.our_score,
                "industry_average": b.industry_average,
                "leader_score": b.leader_score,
                "gap_to_average": b.our_score - b.industry_average,
                "gap_to_leader": b.leader_score - b.our_score,
                "priority_level": b.priority_level,
                "estimated_impact": b.estimated_impact,
                "created_at": b.created_at
            }
            for b in benchmarks
        ]
    }


@router.get("/benchmarks/{benchmark_id}")
async def get_benchmark_details(
    benchmark_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get detailed benchmark analysis"""
    
    result = await db.execute(
        select(CompetitiveBenchmark).where(CompetitiveBenchmark.id == benchmark_id)
    )
    benchmark = result.scalar_one_or_none()
    
    if not benchmark:
        raise HTTPException(status_code=404, detail="Benchmark not found")
    
    return {
        "benchmark": {
            "id": str(benchmark.id),
            "name": benchmark.name,
            "category": benchmark.category,
            "scores": {
                "our_score": benchmark.our_score,
                "industry_average": benchmark.industry_average,
                "leader_score": benchmark.leader_score
            },
            "comparison_metrics": benchmark.comparison_metrics,
            "gaps_identified": benchmark.gaps_identified,
            "improvement_areas": benchmark.improvement_areas,
            "competitive_advantages": benchmark.competitive_advantages,
            "recommended_initiatives": benchmark.recommended_initiatives,
            "priority_level": benchmark.priority_level,
            "estimated_impact": benchmark.estimated_impact,
            "created_at": benchmark.created_at,
            "updated_at": benchmark.updated_at
        }
    }


# Check for alerts (background task)

@router.post("/check-alerts")
async def check_for_competitive_alerts(
    workspace_id: str,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Manually trigger alert checking"""
    
    background_tasks.add_task(
        check_alerts_task,
        workspace_id,
        db
    )
    
    return {"message": "Alert check initiated"}


# Helper functions

async def perform_deep_analysis(
    competitor_id: str,
    db: AsyncSession
):
    """Perform deep competitor analysis (background task)"""
    
    service = CompetitorAnalysisService()
    
    # Detect campaigns
    await service.detect_campaigns(competitor_id, db)
    
    # Monitor content
    await service.monitor_content(competitor_id, db)
    
    # Take snapshot
    result = await db.execute(
        select(Competitor).where(Competitor.id == competitor_id)
    )
    competitor = result.scalar_one_or_none()
    
    if competitor:
        snapshot = CompetitorSnapshot(
            competitor_id=competitor_id,
            snapshot_type='analysis',
            metrics={
                'threat_level': competitor.threat_level,
                'products_count': len(competitor.products),
                'active_campaigns': len([c for c in competitor.campaigns if c.is_active]),
                'content_pieces': len(competitor.content),
                'market_share': competitor.estimated_market_share
            }
        )
        db.add(snapshot)
        
        await db.commit()


async def check_alerts_task(
    workspace_id: str,
    db: AsyncSession
):
    """Check for competitive alerts (background task)"""
    
    service = CompetitorAnalysisService()
    
    await service.check_for_alerts(
        workspace_id=workspace_id,
        db=db
    )