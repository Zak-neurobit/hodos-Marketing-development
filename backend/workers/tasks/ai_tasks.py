"""
AI-related Celery tasks for content generation and analysis
"""

from celery import shared_task
from celery.utils.log import get_task_logger
from typing import Dict, List, Any, Optional
from datetime import datetime
import asyncio
import json

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from core.database import async_session_maker
from models.workspace import Workspace
from models.campaign import Campaign
from models.ai_content import AIContent, ContentType, ContentStatus
from services.openai_service import openai_service
from agents.marketing_crew_v2 import get_marketing_crew
from agents.autonomous_marketing_system import get_autonomous_system

logger = get_task_logger(__name__)


@shared_task(name='ai.generate.ad_copy', bind=True, max_retries=3)
def generate_ad_copy(
    self,
    workspace_id: str,
    campaign_id: str,
    prompt: str,
    platform: str,
    variations: int = 3
):
    """Generate ad copy using OpenAI"""
    try:
        logger.info(f"Generating ad copy for campaign {campaign_id}")
        
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        result = loop.run_until_complete(
            _generate_ad_copy_async(workspace_id, campaign_id, prompt, platform, variations)
        )
        
        logger.info(f"Generated {len(result['variations'])} ad copy variations")
        return result
        
    except Exception as e:
        logger.error(f"Ad copy generation failed: {str(e)}")
        self.retry(countdown=60)


async def _generate_ad_copy_async(
    workspace_id: str,
    campaign_id: str,
    prompt: str,
    platform: str,
    variations: int
):
    """Async implementation of ad copy generation"""
    async with async_session_maker() as db:
        # Get workspace for subscription
        result = await db.execute(
            select(Workspace).where(Workspace.id == workspace_id)
        )
        workspace = result.scalar_one_or_none()
        
        if not workspace or not workspace.subscription:
            raise ValueError("No active subscription found")
        
        # Generate ad copy
        result = await openai_service.generate_ad_copy(
            db,
            str(workspace.subscription.id),
            prompt,
            platform,
            tone="professional",
            length="medium",
            include_cta=True
        )
        
        # Store generated content
        for i, variation in enumerate(result['variations']):
            ai_content = AIContent(
                workspace_id=workspace_id,
                campaign_id=campaign_id,
                content_type=ContentType.AD_COPY,
                platform=platform,
                content={
                    "headline": variation.get("headline"),
                    "body": variation.get("body"),
                    "cta": variation.get("cta")
                },
                prompt_used=prompt,
                model_used=result['model'],
                tokens_used=result['tokens_used'] // variations,
                cost=result['cost'] / variations,
                status=ContentStatus.APPROVED
            )
            db.add(ai_content)
        
        await db.commit()
        
        return {
            "variations": result['variations'],
            "tokens_used": result['tokens_used'],
            "cost": result['cost']
        }


@shared_task(name='ai.generate.images', bind=True, max_retries=2)
def generate_images(
    self,
    workspace_id: str,
    campaign_id: str,
    prompt: str,
    num_images: int = 1,
    size: str = "1024x1024"
):
    """Generate images using DALL-E 3"""
    try:
        logger.info(f"Generating {num_images} images for campaign {campaign_id}")
        
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        result = loop.run_until_complete(
            _generate_images_async(workspace_id, campaign_id, prompt, num_images, size)
        )
        
        logger.info(f"Generated {len(result['images'])} images")
        return result
        
    except Exception as e:
        logger.error(f"Image generation failed: {str(e)}")
        self.retry(countdown=120)


async def _generate_images_async(
    workspace_id: str,
    campaign_id: str,
    prompt: str,
    num_images: int,
    size: str
):
    """Async implementation of image generation"""
    async with async_session_maker() as db:
        # Get workspace
        result = await db.execute(
            select(Workspace).where(Workspace.id == workspace_id)
        )
        workspace = result.scalar_one_or_none()
        
        if not workspace or not workspace.subscription:
            raise ValueError("No active subscription found")
        
        # Generate images
        result = await openai_service.generate_image(
            db,
            str(workspace.subscription.id),
            prompt,
            size=size,
            n=num_images
        )
        
        # Store generated content
        for image_data in result['images']:
            ai_content = AIContent(
                workspace_id=workspace_id,
                campaign_id=campaign_id,
                content_type=ContentType.IMAGE,
                platform="all",
                content={
                    "url": image_data['url'],
                    "revised_prompt": image_data['revised_prompt']
                },
                prompt_used=prompt,
                model_used="dall-e-3",
                tokens_used=0,  # DALL-E doesn't use tokens
                cost=result['cost'] / num_images,
                status=ContentStatus.APPROVED
            )
            db.add(ai_content)
        
        await db.commit()
        
        return result


@shared_task(name='ai.analyze.optimize_all_campaigns', bind=True)
def optimize_all_campaigns_ai(self):
    """Run AI optimization on all active campaigns"""
    try:
        logger.info("Starting AI optimization for all campaigns")
        
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        result = loop.run_until_complete(_optimize_all_campaigns_async())
        
        logger.info(f"AI optimization completed for {result['campaigns_optimized']} campaigns")
        return result
        
    except Exception as e:
        logger.error(f"AI optimization failed: {str(e)}")
        raise


async def _optimize_all_campaigns_async():
    """Async implementation of AI campaign optimization"""
    async with async_session_maker() as db:
        # Get all workspaces with active subscriptions
        result = await db.execute(
            select(Workspace).where(
                Workspace.subscription.has()
            )
        )
        workspaces = result.scalars().all()
        
        total_optimized = 0
        optimization_results = []
        
        for workspace in workspaces:
            try:
                # Use autonomous system
                autonomous_system = get_autonomous_system(db)
                
                result = await autonomous_system.autonomous_campaign_optimization(
                    workspace_id=str(workspace.id),
                    optimization_goals=[
                        "maximize_roas",
                        "reduce_cpa",
                        "increase_conversions",
                        "improve_ctr"
                    ],
                    constraints={
                        "risk_level": "balanced",
                        "preserve_budget": True
                    }
                )
                
                total_optimized += result['campaigns_analyzed']
                optimization_results.append({
                    "workspace_id": str(workspace.id),
                    "campaigns_optimized": result['campaigns_analyzed'],
                    "insight_id": result['insight_id']
                })
                
            except Exception as e:
                logger.error(f"Optimization failed for workspace {workspace.id}: {str(e)}")
        
        return {
            "campaigns_optimized": total_optimized,
            "results": optimization_results,
            "timestamp": datetime.utcnow().isoformat()
        }


@shared_task(name='ai.analyze.competitor_analysis', bind=True)
def analyze_competitors(
    self,
    workspace_id: str,
    industry: str,
    competitors: List[str]
):
    """Perform AI-driven competitor analysis"""
    try:
        logger.info(f"Analyzing competitors for workspace {workspace_id}")
        
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        result = loop.run_until_complete(
            _analyze_competitors_async(workspace_id, industry, competitors)
        )
        
        logger.info("Competitor analysis completed")
        return result
        
    except Exception as e:
        logger.error(f"Competitor analysis failed: {str(e)}")
        raise


async def _analyze_competitors_async(
    workspace_id: str,
    industry: str,
    competitors: List[str]
):
    """Async implementation of competitor analysis"""
    async with async_session_maker() as db:
        # Use autonomous system for analysis
        autonomous_system = get_autonomous_system(db)
        
        result = await autonomous_system.competitive_analysis(
            workspace_id=workspace_id,
            industry=industry,
            competitors=competitors
        )
        
        return result


@shared_task(name='ai.generate.landing_page_copy', bind=True)
def generate_landing_page_copy(
    self,
    workspace_id: str,
    product_info: Dict[str, Any],
    page_type: str,
    conversion_goal: str
):
    """Generate complete landing page copy"""
    try:
        logger.info(f"Generating landing page copy for workspace {workspace_id}")
        
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        result = loop.run_until_complete(
            _generate_landing_page_copy_async(
                workspace_id, product_info, page_type, conversion_goal
            )
        )
        
        logger.info("Landing page copy generated successfully")
        return result
        
    except Exception as e:
        logger.error(f"Landing page copy generation failed: {str(e)}")
        raise


async def _generate_landing_page_copy_async(
    workspace_id: str,
    product_info: Dict[str, Any],
    page_type: str,
    conversion_goal: str
):
    """Async implementation of landing page copy generation"""
    async with async_session_maker() as db:
        # Get workspace
        result = await db.execute(
            select(Workspace).where(Workspace.id == workspace_id)
        )
        workspace = result.scalar_one_or_none()
        
        if not workspace or not workspace.subscription:
            raise ValueError("No active subscription found")
        
        # Generate landing page copy
        result = await openai_service.generate_landing_page_copy(
            db,
            str(workspace.subscription.id),
            product_info,
            page_type,
            conversion_goal
        )
        
        # Store as AI content
        ai_content = AIContent(
            workspace_id=workspace_id,
            content_type=ContentType.LANDING_PAGE,
            platform="web",
            content=result['landing_page'],
            prompt_used=f"Landing page for {product_info.get('name', 'product')}",
            model_used=result['model'],
            tokens_used=result['tokens_used'],
            cost=0.0,  # Cost tracked in usage
            status=ContentStatus.APPROVED
        )
        db.add(ai_content)
        await db.commit()
        
        return {
            "content_id": str(ai_content.id),
            "landing_page": result['landing_page'],
            "tokens_used": result['tokens_used']
        }


@shared_task(name='ai.monitor.continuous_monitoring', bind=True)
def continuous_monitoring(self, workspace_id: str):
    """Run continuous AI monitoring for a workspace"""
    try:
        logger.info(f"Starting continuous monitoring for workspace {workspace_id}")
        
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        # This task runs indefinitely
        loop.run_until_complete(
            _continuous_monitoring_async(workspace_id)
        )
        
    except Exception as e:
        logger.error(f"Continuous monitoring failed: {str(e)}")
        # Restart monitoring after error
        self.retry(countdown=300)


async def _continuous_monitoring_async(workspace_id: str):
    """Async implementation of continuous monitoring"""
    async with async_session_maker() as db:
        autonomous_system = get_autonomous_system(db)
        
        # Run monitoring (this is an infinite loop)
        await autonomous_system.continuous_monitoring_mode(
            workspace_id=workspace_id,
            monitoring_interval_minutes=30
        )


@shared_task(name='ai.crew.analyze_campaign', bind=True)
def analyze_campaign_with_crew(
    self,
    campaign_id: str,
    date_range_days: int = 7
):
    """Analyze campaign using marketing crew"""
    try:
        logger.info(f"Analyzing campaign {campaign_id} with AI crew")
        
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        result = loop.run_until_complete(
            _analyze_campaign_with_crew_async(campaign_id, date_range_days)
        )
        
        logger.info("Campaign analysis with crew completed")
        return result
        
    except Exception as e:
        logger.error(f"Campaign analysis failed: {str(e)}")
        raise


async def _analyze_campaign_with_crew_async(
    campaign_id: str,
    date_range_days: int
):
    """Async implementation of crew campaign analysis"""
    async with async_session_maker() as db:
        marketing_crew = get_marketing_crew(db)
        
        result = await marketing_crew.analyze_campaign_performance(
            campaign_id=campaign_id,
            date_range_days=date_range_days
        )
        
        return result