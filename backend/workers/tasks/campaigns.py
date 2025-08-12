"""
Campaign-related Celery tasks
"""

from celery import shared_task
from celery.utils.log import get_task_logger
from typing import Dict, List, Any
from datetime import datetime, timedelta
import asyncio

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from core.database import async_session_maker
from models.campaign import Campaign, CampaignStatus
from models.workspace import Workspace
from models.platform_integration import PlatformIntegration, IntegrationStatus
from services.facebook_ads_service import facebook_ads_service
from services.google_ads_service import google_ads_service
from agents.autonomous_marketing_system import get_autonomous_system

logger = get_task_logger(__name__)


@shared_task(name='campaigns.sync.sync_all_campaigns', bind=True, max_retries=3)
def sync_all_campaigns(self):
    """Sync all campaigns from connected platforms"""
    try:
        logger.info("Starting campaign sync for all workspaces")
        
        # Run async function in sync context
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        result = loop.run_until_complete(_sync_all_campaigns_async())
        
        logger.info(f"Campaign sync completed. Synced {result['total_synced']} campaigns")
        return result
        
    except Exception as e:
        logger.error(f"Campaign sync failed: {str(e)}")
        self.retry(countdown=300)  # Retry after 5 minutes


async def _sync_all_campaigns_async():
    """Async implementation of campaign sync"""
    async with async_session_maker() as db:
        # Get all active integrations
        result = await db.execute(
            select(PlatformIntegration).where(
                PlatformIntegration.status == IntegrationStatus.ACTIVE
            )
        )
        integrations = result.scalars().all()
        
        total_synced = 0
        sync_errors = []
        
        for integration in integrations:
            try:
                if integration.platform == "facebook":
                    sync_log = await facebook_ads_service.sync_campaigns(db, integration)
                    total_synced += sync_log.records_synced
                elif integration.platform == "google":
                    sync_log = await google_ads_service.sync_campaigns(db, integration)
                    total_synced += sync_log.records_synced
                # Add more platforms as implemented
                
            except Exception as e:
                sync_errors.append({
                    "integration_id": str(integration.id),
                    "platform": integration.platform,
                    "error": str(e)
                })
                logger.error(f"Sync failed for {integration.platform}: {str(e)}")
        
        return {
            "total_synced": total_synced,
            "errors": sync_errors,
            "timestamp": datetime.utcnow().isoformat()
        }


@shared_task(name='campaigns.optimize.check_performance', bind=True)
def check_campaign_performance(self):
    """Check campaign performance and trigger optimizations"""
    try:
        logger.info("Checking campaign performance")
        
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        result = loop.run_until_complete(_check_performance_async())
        
        logger.info(f"Performance check completed. {result['campaigns_flagged']} campaigns need optimization")
        return result
        
    except Exception as e:
        logger.error(f"Performance check failed: {str(e)}")
        raise


async def _check_performance_async():
    """Async implementation of performance check"""
    async with async_session_maker() as db:
        # Get all active campaigns
        result = await db.execute(
            select(Campaign).where(
                Campaign.status == CampaignStatus.ACTIVE
            )
        )
        campaigns = result.scalars().all()
        
        campaigns_flagged = 0
        optimization_triggers = []
        
        for campaign in campaigns:
            # Check performance metrics
            if campaign.ctr and campaign.ctr < 1.0:  # CTR below 1%
                campaigns_flagged += 1
                optimization_triggers.append({
                    "campaign_id": str(campaign.id),
                    "trigger": "low_ctr",
                    "value": campaign.ctr
                })
                # Trigger optimization task
                optimize_campaign.delay(str(campaign.id), ["improve_ctr"])
            
            if campaign.spend > campaign.daily_budget * 1.2:  # 20% over budget
                campaigns_flagged += 1
                optimization_triggers.append({
                    "campaign_id": str(campaign.id),
                    "trigger": "overspend",
                    "value": campaign.spend
                })
                # Trigger budget optimization
                optimize_campaign.delay(str(campaign.id), ["control_spend"])
        
        return {
            "campaigns_checked": len(campaigns),
            "campaigns_flagged": campaigns_flagged,
            "triggers": optimization_triggers,
            "timestamp": datetime.utcnow().isoformat()
        }


@shared_task(name='campaigns.optimize.optimize_campaign', bind=True, max_retries=3)
def optimize_campaign(self, campaign_id: str, optimization_goals: List[str]):
    """Optimize a specific campaign"""
    try:
        logger.info(f"Optimizing campaign {campaign_id} with goals: {optimization_goals}")
        
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        result = loop.run_until_complete(
            _optimize_campaign_async(campaign_id, optimization_goals)
        )
        
        logger.info(f"Campaign optimization completed for {campaign_id}")
        return result
        
    except Exception as e:
        logger.error(f"Campaign optimization failed: {str(e)}")
        self.retry(countdown=600)  # Retry after 10 minutes


async def _optimize_campaign_async(campaign_id: str, optimization_goals: List[str]):
    """Async implementation of campaign optimization"""
    async with async_session_maker() as db:
        # Get campaign
        result = await db.execute(
            select(Campaign).where(Campaign.id == campaign_id)
        )
        campaign = result.scalar_one_or_none()
        
        if not campaign:
            raise ValueError(f"Campaign {campaign_id} not found")
        
        # Use autonomous system for optimization
        autonomous_system = get_autonomous_system(db)
        
        optimization_result = await autonomous_system.autonomous_campaign_optimization(
            workspace_id=str(campaign.workspace_id),
            optimization_goals=optimization_goals,
            constraints={"campaign_ids": [campaign_id]}
        )
        
        return {
            "campaign_id": campaign_id,
            "optimization_result": optimization_result,
            "timestamp": datetime.utcnow().isoformat()
        }


@shared_task(name='campaigns.create.create_campaign', bind=True)
def create_campaign_task(
    self,
    workspace_id: str,
    campaign_data: Dict[str, Any],
    platform: str
):
    """Create a new campaign on specified platform"""
    try:
        logger.info(f"Creating {platform} campaign for workspace {workspace_id}")
        
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        result = loop.run_until_complete(
            _create_campaign_async(workspace_id, campaign_data, platform)
        )
        
        logger.info(f"Campaign created successfully: {result['campaign_id']}")
        return result
        
    except Exception as e:
        logger.error(f"Campaign creation failed: {str(e)}")
        raise


async def _create_campaign_async(
    workspace_id: str,
    campaign_data: Dict[str, Any],
    platform: str
):
    """Async implementation of campaign creation"""
    async with async_session_maker() as db:
        # Get platform integration
        result = await db.execute(
            select(PlatformIntegration).where(
                PlatformIntegration.workspace_id == workspace_id,
                PlatformIntegration.platform == platform,
                PlatformIntegration.status == IntegrationStatus.ACTIVE
            )
        )
        integration = result.scalar_one_or_none()
        
        if not integration:
            raise ValueError(f"No active {platform} integration found")
        
        # Create campaign in database
        campaign = Campaign(
            workspace_id=workspace_id,
            name=campaign_data["name"],
            platform=platform,
            status=CampaignStatus.DRAFT,
            daily_budget=campaign_data.get("daily_budget"),
            lifetime_budget=campaign_data.get("lifetime_budget"),
            config=campaign_data
        )
        db.add(campaign)
        await db.commit()
        
        # Create on platform
        if platform == "facebook":
            # Implementation for Facebook campaign creation
            pass
        elif platform == "google":
            # Implementation for Google campaign creation
            pass
        
        return {
            "campaign_id": str(campaign.id),
            "platform": platform,
            "status": "created"
        }


@shared_task(name='campaigns.pause.pause_underperforming', bind=True)
def pause_underperforming_campaigns(self):
    """Automatically pause underperforming campaigns"""
    try:
        logger.info("Checking for underperforming campaigns to pause")
        
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        result = loop.run_until_complete(_pause_underperforming_async())
        
        logger.info(f"Paused {result['campaigns_paused']} underperforming campaigns")
        return result
        
    except Exception as e:
        logger.error(f"Failed to pause campaigns: {str(e)}")
        raise


async def _pause_underperforming_async():
    """Async implementation of pausing underperforming campaigns"""
    async with async_session_maker() as db:
        # Define underperformance criteria
        min_ctr = 0.5  # 0.5% CTR
        max_cpa = 50.0  # $50 CPA
        min_roas = 1.5  # 1.5x ROAS
        
        # Get campaigns that meet criteria
        result = await db.execute(
            select(Campaign).where(
                Campaign.status == CampaignStatus.ACTIVE,
                Campaign.impressions > 10000  # Minimum impressions for statistical significance
            )
        )
        campaigns = result.scalars().all()
        
        campaigns_paused = 0
        paused_details = []
        
        for campaign in campaigns:
            should_pause = False
            reasons = []
            
            # Check CTR
            if campaign.clicks and campaign.impressions:
                ctr = (campaign.clicks / campaign.impressions) * 100
                if ctr < min_ctr:
                    should_pause = True
                    reasons.append(f"Low CTR: {ctr:.2f}%")
            
            # Check CPA
            if campaign.conversions and campaign.spend:
                cpa = campaign.spend / campaign.conversions
                if cpa > max_cpa:
                    should_pause = True
                    reasons.append(f"High CPA: ${cpa:.2f}")
            
            # Check ROAS
            if campaign.spend > 0:
                revenue = campaign.conversions * 100  # Assume $100 average order value
                roas = revenue / campaign.spend
                if roas < min_roas:
                    should_pause = True
                    reasons.append(f"Low ROAS: {roas:.2f}x")
            
            if should_pause:
                campaign.status = CampaignStatus.PAUSED
                campaigns_paused += 1
                paused_details.append({
                    "campaign_id": str(campaign.id),
                    "campaign_name": campaign.name,
                    "reasons": reasons
                })
                
                # Pause on platform
                # Implementation depends on platform
        
        await db.commit()
        
        return {
            "campaigns_checked": len(campaigns),
            "campaigns_paused": campaigns_paused,
            "details": paused_details,
            "timestamp": datetime.utcnow().isoformat()
        }