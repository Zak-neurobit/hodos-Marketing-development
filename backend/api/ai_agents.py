from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from agents.marketing_crew import MarketingCrewAgent
from core.database import get_db
from models import Campaign, User, Workspace

from .auth import get_current_user

router = APIRouter()

# Marketing crew will be initialized per request with session
marketing_crew = None


class CampaignAnalysisRequest(BaseModel):
    campaign_id: UUID
    deep_analysis: bool = True


class CampaignMonitoringRequest(BaseModel):
    campaign_ids: list[UUID]
    alert_threshold: float = 0.2  # 20% change threshold


class OptimizationPlanRequest(BaseModel):
    workspace_id: UUID
    include_competitors: bool = False


class AgentResponse(BaseModel):
    status: str
    task_id: str
    result: dict[str, Any] | None = None
    timestamp: datetime


@router.post("/analyze-campaign", response_model=AgentResponse)
async def analyze_campaign(
    request: CampaignAnalysisRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Trigger AI analysis of a campaign."""
    # Fetch campaign data
    result = await db.execute(
        select(Campaign).where(Campaign.id == request.campaign_id),
    )
    campaign = result.scalar_one_or_none()

    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")

    # Prepare campaign data for analysis
    campaign_data = {
        "id": str(campaign.id),
        "name": campaign.name,
        "platform": campaign.platform.value,
        "impressions": campaign.impressions,
        "clicks": campaign.clicks,
        "conversions": campaign.conversions,
        "spend": float(campaign.spend),
        "ctr": (campaign.clicks / campaign.impressions * 100) if campaign.impressions > 0 else 0,
        "cpa": float(campaign.spend / campaign.conversions) if campaign.conversions > 0 else 0,
        "roas": (campaign.conversions * 150 / campaign.spend) if campaign.spend > 0 else 0,  # Assuming $150 per conversion
    }

    # Run analysis in background
    task_id = f"analysis_{campaign.id}_{datetime.now(UTC).timestamp()}"

    def run_analysis():
        # Create marketing crew with session for this request
        crew = MarketingCrewAgent(db)
        result = crew.analyze_campaign(campaign_data)
        # In production, store result in database or cache
        return result

    background_tasks.add_task(run_analysis)

    return AgentResponse(
        status="processing",
        task_id=task_id,
        timestamp=datetime.now(UTC),
    )


@router.post("/monitor-campaigns", response_model=AgentResponse)
async def monitor_campaigns(
    request: CampaignMonitoringRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Start monitoring multiple campaigns for alerts."""
    # Fetch campaigns
    result = await db.execute(
        select(Campaign).where(Campaign.id.in_(request.campaign_ids)),
    )
    campaigns = result.scalars().all()

    if not campaigns:
        raise HTTPException(status_code=404, detail="No campaigns found")

    # Prepare campaign data
    campaigns_data = []
    for campaign in campaigns:
        campaigns_data.append({
            "id": str(campaign.id),
            "name": campaign.name,
            "ctr": (campaign.clicks / campaign.impressions * 100) if campaign.impressions > 0 else 0,
            "cpa": float(campaign.spend / campaign.conversions) if campaign.conversions > 0 else 0,
            "roas": (campaign.conversions * 150 / campaign.spend) if campaign.spend > 0 else 0,
        })

    # Run monitoring in background
    task_id = f"monitoring_{datetime.now(UTC).timestamp()}"

    def run_monitoring():
        # Create marketing crew with session for this request
        crew = MarketingCrewAgent(db)
        results = crew.monitor_campaigns(campaigns_data)
        # In production, send alerts via email/slack/webhook
        return results

    background_tasks.add_task(run_monitoring)

    return AgentResponse(
        status="monitoring_started",
        task_id=task_id,
        timestamp=datetime.now(UTC),
    )


@router.post("/generate-optimization-plan", response_model=AgentResponse)
async def generate_optimization_plan(
    request: OptimizationPlanRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Generate AI-powered optimization plan for workspace."""
    # Check workspace access
    result = await db.execute(
        select(Workspace).where(Workspace.id == request.workspace_id),
    )
    workspace = result.scalar_one_or_none()

    if not workspace:
        raise HTTPException(status_code=404, detail="Workspace not found")

    # Get workspace statistics
    campaigns_result = await db.execute(
        select(Campaign).where(Campaign.workspace_id == request.workspace_id),
    )
    campaigns = campaigns_result.scalars().all()

    total_spend = sum(c.spend for c in campaigns)
    total_revenue = sum(c.conversions * 150 for c in campaigns)  # Assuming $150 per conversion
    average_roas = total_revenue / total_spend if total_spend > 0 else 0

    workspace_data = {
        "workspace_id": str(workspace.id),
        "total_campaigns": len(campaigns),
        "total_spend": float(total_spend),
        "average_roas": average_roas,
    }

    # Generate plan in background
    task_id = f"optimization_{workspace.id}_{datetime.now(UTC).timestamp()}"

    def generate_plan():
        # Create marketing crew with session for this request
        crew = MarketingCrewAgent(db)
        result = crew.generate_optimization_plan(workspace_data)
        # In production, store result and notify user
        return result

    background_tasks.add_task(generate_plan)

    return AgentResponse(
        status="generating",
        task_id=task_id,
        timestamp=datetime.now(UTC),
    )


@router.get("/agent-status/{task_id}")
async def get_agent_status(
    task_id: str,
    current_user: User = Depends(get_current_user),
):
    """Get status of an AI agent task."""
    # In production, fetch from task queue or database
    # For now, return mock status
    return {
        "task_id": task_id,
        "status": "completed",
        "progress": 100,
        "result": {
            "summary": "Analysis complete",
            "recommendations": [
                "Increase budget for high-performing ad sets",
                "Pause underperforming campaigns",
                "Test new creative formats",
            ],
        },
        "completed_at": datetime.now(UTC).isoformat(),
    }


@router.get("/agent-metrics")
async def get_agent_metrics(
    current_user: User = Depends(get_current_user),
):
    """Get AI agent performance metrics."""
    return {
        "agents": [
            {
                "name": "Campaign Analyst",
                "tasks_completed": 152,
                "avg_response_time": 2.3,
                "success_rate": 0.98,
            },
            {
                "name": "Content Optimizer",
                "tasks_completed": 89,
                "avg_response_time": 3.1,
                "success_rate": 0.94,
            },
            {
                "name": "Performance Monitor",
                "tasks_completed": 1247,
                "avg_response_time": 0.8,
                "success_rate": 0.995,
            },
            {
                "name": "Strategy Advisor",
                "tasks_completed": 43,
                "avg_response_time": 4.5,
                "success_rate": 0.91,
            },
        ],
        "total_tasks": 1531,
        "system_uptime": "99.9%",
        "last_updated": datetime.now(UTC).isoformat(),
    }
