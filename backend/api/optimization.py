"""
Campaign Optimization API Endpoints
"""

from typing import List, Optional, Dict, Any
from datetime import date, datetime
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel, Field
from loguru import logger

from core.database import get_db
from models import User, Workspace, Campaign, PlatformType
from services.campaign_manager import CampaignManager, PlatformManager
from services.optimization_engine import (
    OptimizationEngine,
    OptimizationStrategy,
    OptimizationRule
)
from .auth import get_current_user

router = APIRouter()

# Global instances
platform_manager = PlatformManager()
campaign_manager = CampaignManager(platform_manager)
optimization_engine = OptimizationEngine(campaign_manager)


class CampaignAnalysisRequest(BaseModel):
    """Request for campaign analysis"""
    platform: PlatformType
    campaign_id: str
    lookback_days: int = Field(default=7, ge=1, le=90)


class BudgetOptimizationRequest(BaseModel):
    """Request for budget optimization"""
    campaigns: List[Dict[str, Any]] = Field(..., description="List of campaigns with platform and campaign_id")
    total_budget: float = Field(..., gt=0)
    strategy: OptimizationStrategy = Field(default=OptimizationStrategy.MAXIMIZE_ROAS)
    constraints: Optional[Dict[str, Any]] = Field(default=None, description="Budget constraints")


class ABTestRequest(BaseModel):
    """Request to create A/B test"""
    platform: PlatformType
    account_id: str
    base_campaign_id: str
    test_variations: List[Dict[str, Any]] = Field(..., description="List of variations to test")
    traffic_split: Optional[List[float]] = Field(default=None, description="Traffic split percentages")
    duration_days: int = Field(default=14, ge=7, le=30)


class ABTestAnalysisRequest(BaseModel):
    """Request to analyze A/B test"""
    test_config: Dict[str, Any] = Field(..., description="Test configuration returned from creation")


class OptimizationRuleRequest(BaseModel):
    """Custom optimization rule"""
    name: str
    condition: str = Field(..., description="Rule condition (e.g., 'roas < 2.0')")
    action: str = Field(..., description="Action to take (pause, scale_budget, etc.)")
    parameters: Dict[str, Any] = Field(default={})


class ApplyRulesRequest(BaseModel):
    """Request to apply optimization rules"""
    campaigns: List[Dict[str, Any]]
    custom_rules: Optional[List[OptimizationRuleRequest]] = None


@router.post("/analyze")
async def analyze_campaign(
    request: CampaignAnalysisRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Analyze campaign performance and get recommendations"""
    
    try:
        # Verify campaign access
        result = await db.execute(
            select(Campaign).where(
                Campaign.platform == request.platform,
                Campaign.platform_campaign_id == request.campaign_id
            )
        )
        campaign = result.scalar_one_or_none()
        
        if not campaign:
            raise HTTPException(status_code=404, detail="Campaign not found")
        
        # Verify workspace access
        result = await db.execute(
            select(Workspace).where(
                Workspace.id == campaign.workspace_id,
                Workspace.owner_id == current_user.id
            )
        )
        workspace = result.scalar_one_or_none()
        
        if not workspace:
            raise HTTPException(status_code=403, detail="Access denied")
        
        # Analyze campaign
        analysis = await optimization_engine.analyze_campaign_performance(
            request.platform,
            request.campaign_id,
            request.lookback_days
        )
        
        return analysis
        
    except Exception as e:
        logger.error(f"Error analyzing campaign: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/optimize-budget")
async def optimize_budget(
    request: BudgetOptimizationRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Optimize budget allocation across campaigns"""
    
    try:
        # Verify campaign access for all campaigns
        campaign_ids = [c["campaign_id"] for c in request.campaigns]
        
        result = await db.execute(
            select(Campaign).where(Campaign.platform_campaign_id.in_(campaign_ids))
        )
        campaigns = result.scalars().all()
        
        if len(campaigns) != len(campaign_ids):
            raise HTTPException(status_code=404, detail="Some campaigns not found")
        
        # Verify workspace access
        workspace_ids = {c.workspace_id for c in campaigns}
        result = await db.execute(
            select(Workspace).where(
                Workspace.id.in_(workspace_ids),
                Workspace.owner_id == current_user.id
            )
        )
        workspaces = result.scalars().all()
        
        if len(workspaces) != len(workspace_ids):
            raise HTTPException(status_code=403, detail="Access denied to some campaigns")
        
        # Optimize budget
        optimization_result = await optimization_engine.optimize_budget_allocation(
            request.campaigns,
            request.total_budget,
            request.strategy,
            request.constraints
        )
        
        return optimization_result
        
    except Exception as e:
        logger.error(f"Error optimizing budget: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/ab-test/create")
async def create_ab_test(
    request: ABTestRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Create A/B test for a campaign"""
    
    try:
        # Verify campaign access
        result = await db.execute(
            select(Campaign).where(
                Campaign.platform == request.platform,
                Campaign.platform_campaign_id == request.base_campaign_id
            )
        )
        campaign = result.scalar_one_or_none()
        
        if not campaign:
            raise HTTPException(status_code=404, detail="Campaign not found")
        
        # Verify workspace access
        result = await db.execute(
            select(Workspace).where(
                Workspace.id == campaign.workspace_id,
                Workspace.owner_id == current_user.id
            )
        )
        workspace = result.scalar_one_or_none()
        
        if not workspace:
            raise HTTPException(status_code=403, detail="Access denied")
        
        # Create A/B test
        test_config = await optimization_engine.run_ab_test(
            request.platform,
            request.account_id,
            request.base_campaign_id,
            request.test_variations,
            request.traffic_split,
            request.duration_days
        )
        
        # Store test config in background
        background_tasks.add_task(
            store_ab_test_config,
            db,
            workspace.id,
            test_config
        )
        
        return test_config
        
    except Exception as e:
        logger.error(f"Error creating A/B test: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/ab-test/analyze")
async def analyze_ab_test(
    request: ABTestAnalysisRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Analyze A/B test results"""
    
    try:
        # Analyze test results
        analysis = await optimization_engine.analyze_ab_test_results(
            request.test_config
        )
        
        return analysis
        
    except Exception as e:
        logger.error(f"Error analyzing A/B test: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/rules/apply")
async def apply_optimization_rules(
    request: ApplyRulesRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Apply optimization rules to campaigns"""
    
    try:
        # Verify campaign access
        campaign_ids = [c["campaign_id"] for c in request.campaigns]
        
        result = await db.execute(
            select(Campaign).where(Campaign.platform_campaign_id.in_(campaign_ids))
        )
        campaigns = result.scalars().all()
        
        if len(campaigns) != len(campaign_ids):
            raise HTTPException(status_code=404, detail="Some campaigns not found")
        
        # Verify workspace access
        workspace_ids = {c.workspace_id for c in campaigns}
        result = await db.execute(
            select(Workspace).where(
                Workspace.id.in_(workspace_ids),
                Workspace.owner_id == current_user.id
            )
        )
        workspaces = result.scalars().all()
        
        if len(workspaces) != len(workspace_ids):
            raise HTTPException(status_code=403, detail="Access denied to some campaigns")
        
        # Convert custom rules if provided
        custom_rules = None
        if request.custom_rules:
            custom_rules = [
                OptimizationRule(
                    name=rule.name,
                    condition=rule.condition,
                    action=rule.action,
                    parameters=rule.parameters
                )
                for rule in request.custom_rules
            ]
        
        # Apply rules
        actions_taken = await optimization_engine.apply_optimization_rules(
            request.campaigns,
            custom_rules
        )
        
        return {
            "campaigns_processed": len(request.campaigns),
            "campaigns_with_actions": len(actions_taken),
            "actions_taken": actions_taken,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error applying optimization rules: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/rules")
async def list_optimization_rules(
    current_user: User = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    """List available optimization rules"""
    
    rules = []
    for rule in optimization_engine.rules:
        rules.append({
            "name": rule.name,
            "condition": rule.condition,
            "action": rule.action,
            "parameters": rule.parameters,
            "last_applied": rule.last_applied.isoformat() if rule.last_applied else None,
            "applications_count": rule.applications_count
        })
    
    return rules


@router.get("/strategies")
async def list_optimization_strategies(
    current_user: User = Depends(get_current_user)
) -> List[Dict[str, str]]:
    """List available optimization strategies"""
    
    strategies = []
    for strategy in OptimizationStrategy:
        strategies.append({
            "value": strategy.value,
            "name": strategy.name,
            "description": get_strategy_description(strategy)
        })
    
    return strategies


# Helper functions
def get_strategy_description(strategy: OptimizationStrategy) -> str:
    """Get human-readable description for strategy"""
    descriptions = {
        OptimizationStrategy.MAXIMIZE_ROAS: "Optimize budget to maximize return on ad spend",
        OptimizationStrategy.MINIMIZE_CPA: "Optimize budget to minimize cost per acquisition",
        OptimizationStrategy.MAXIMIZE_CONVERSIONS: "Optimize budget to maximize total conversions",
        OptimizationStrategy.MAXIMIZE_REACH: "Optimize budget to maximize audience reach",
        OptimizationStrategy.BALANCED: "Balanced approach considering multiple performance factors"
    }
    return descriptions.get(strategy, "")


async def store_ab_test_config(
    db: AsyncSession,
    workspace_id: UUID,
    test_config: Dict[str, Any]
):
    """Store A/B test configuration (for background task)"""
    try:
        # In a real implementation, store in a dedicated AB test table
        logger.info(f"Storing A/B test config for workspace {workspace_id}")
        # For now, just log it
        logger.info(f"Test config: {test_config}")
    except Exception as e:
        logger.error(f"Error storing A/B test config: {e}")