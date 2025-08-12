"""
Content Moderation API endpoints
"""

from typing import Dict, Any, List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger

from core.database import get_db
from core.auth import get_current_user
from core.rate_limiter import rate_limit
from models import User, Workspace, Campaign, Ad
from services.content_moderation_service import (
    content_moderation_service,
    ContentCategory,
    ModerationAction
)


router = APIRouter(prefix="/api/v1/moderation")


@router.post("/text")
@rate_limit(tier="standard")
async def moderate_text_content(
    content: str,
    content_type: str = "ad",
    platform: str = "general",
    context: Optional[Dict[str, Any]] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Moderate text content for policy violations"""
    
    # Initialize service if needed
    await content_moderation_service.initialize()
    
    result = await content_moderation_service.moderate_content(
        content=content,
        content_type=content_type,
        platform=platform,
        context=context,
        db=db
    )
    
    # Add user context
    result["user_id"] = str(current_user.id)
    result["workspace_id"] = current_user.workspace_id if hasattr(current_user, 'workspace_id') else None
    
    return {
        "status": "success",
        "data": result
    }


@router.post("/image")
@rate_limit(tier="standard")
async def moderate_image_content(
    image_url: str,
    platform: str = "general",
    context: Optional[Dict[str, Any]] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Moderate image content for policy violations"""
    
    # Initialize service if needed
    await content_moderation_service.initialize()
    
    result = await content_moderation_service.moderate_image(
        image_url=image_url,
        platform=platform,
        context=context,
        db=db
    )
    
    # Add user context
    result["user_id"] = str(current_user.id)
    result["workspace_id"] = current_user.workspace_id if hasattr(current_user, 'workspace_id') else None
    
    return {
        "status": "success",
        "data": result
    }


@router.post("/bulk")
@rate_limit(tier="premium")
async def bulk_moderate_content(
    items: List[Dict[str, Any]],
    platform: str = "general",
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Moderate multiple content items in bulk"""
    
    if len(items) > 100:
        raise HTTPException(
            status_code=400,
            detail="Maximum 100 items per bulk request"
        )
    
    # Initialize service if needed
    await content_moderation_service.initialize()
    
    results = await content_moderation_service.bulk_moderate(
        items=items,
        platform=platform,
        db=db
    )
    
    # Summary statistics
    summary = {
        "total": len(results),
        "approved": sum(1 for r in results if r.get("approved")),
        "rejected": sum(1 for r in results if r.get("action") == ModerationAction.REJECT.value),
        "flagged": sum(1 for r in results if r.get("action") == ModerationAction.FLAG_FOR_REVIEW.value),
        "errors": sum(1 for r in results if "error" in r)
    }
    
    return {
        "status": "success",
        "summary": summary,
        "results": results
    }


@router.post("/campaign/{campaign_id}/moderate")
@rate_limit(tier="premium")
async def moderate_campaign_content(
    campaign_id: str,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Moderate all content in a campaign"""
    
    # Check campaign access
    campaign = await db.get(Campaign, campaign_id)
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    
    # Verify permissions
    if campaign.workspace_id != current_user.workspace_id and not current_user.is_superuser:
        raise HTTPException(status_code=403, detail="Access denied")
    
    # Start background moderation
    background_tasks.add_task(
        _moderate_campaign_background,
        campaign_id,
        str(current_user.id),
        campaign.platform
    )
    
    return {
        "status": "success",
        "message": "Campaign moderation started",
        "campaign_id": campaign_id,
        "estimated_time": "2-5 minutes depending on content volume"
    }


@router.get("/stats")
@rate_limit(tier="standard")
async def get_moderation_stats(
    workspace_id: Optional[str] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Get content moderation statistics"""
    
    # Check workspace access
    if workspace_id:
        workspace = await db.get(Workspace, workspace_id)
        if not workspace or (workspace.owner_id != current_user.id and not current_user.is_superuser):
            raise HTTPException(status_code=403, detail="Access denied")
    elif hasattr(current_user, 'workspace_id'):
        workspace_id = current_user.workspace_id
    
    stats = await content_moderation_service.get_moderation_stats(
        workspace_id=workspace_id,
        start_date=start_date,
        end_date=end_date
    )
    
    return {
        "status": "success",
        "data": stats
    }


@router.get("/history")
@rate_limit(tier="standard")
async def get_moderation_history(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    action: Optional[ModerationAction] = None,
    category: Optional[ContentCategory] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Get moderation history for user's content"""
    
    # In production, query from database
    # For now, return sample data
    history = [
        {
            "moderation_id": "mod_123",
            "timestamp": "2024-01-15T10:30:00Z",
            "content_type": "ad",
            "platform": "facebook",
            "action": "approve",
            "categories": ["safe"],
            "confidence_scores": {"overall": 0.95}
        },
        {
            "moderation_id": "mod_124",
            "timestamp": "2024-01-15T11:00:00Z",
            "content_type": "image",
            "platform": "instagram",
            "action": "flag_for_review",
            "categories": ["trademark"],
            "issues": ["Contains potential trademark: Nike"],
            "confidence_scores": {"trademark": 0.85}
        }
    ]
    
    return {
        "status": "success",
        "data": {
            "total": len(history),
            "limit": limit,
            "offset": offset,
            "items": history
        }
    }


@router.post("/appeal/{moderation_id}")
@rate_limit(tier="standard")
async def appeal_moderation_decision(
    moderation_id: str,
    reason: str,
    additional_context: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Appeal a moderation decision"""
    
    # In production, implement appeal workflow
    # For now, acknowledge the appeal
    
    appeal_id = f"appeal_{moderation_id}_{datetime.utcnow().timestamp()}"
    
    # Log appeal
    from core.audit_logger import audit_logger, AuditEventType, AuditSeverity
    await audit_logger.log_event(
        event_type=AuditEventType.DATA_UPDATED,
        action="moderation_appeal",
        user_id=str(current_user.id),
        severity=AuditSeverity.INFO,
        metadata={
            "moderation_id": moderation_id,
            "appeal_id": appeal_id,
            "reason": reason,
            "additional_context": additional_context
        }
    )
    
    return {
        "status": "success",
        "data": {
            "appeal_id": appeal_id,
            "moderation_id": moderation_id,
            "status": "pending_review",
            "estimated_review_time": "24-48 hours",
            "submitted_at": datetime.utcnow().isoformat()
        }
    }


@router.post("/rules/custom")
@rate_limit(tier="premium")
async def add_custom_moderation_rule(
    rule_type: str,
    pattern: str,
    action: ModerationAction,
    platforms: List[str],
    description: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Add custom moderation rule for workspace"""
    
    # Check admin permissions
    if not current_user.is_superuser:
        # Check if user has workspace admin role
        if not hasattr(current_user, 'role') or current_user.role != 'admin':
            raise HTTPException(status_code=403, detail="Admin access required")
    
    rule_id = f"rule_{current_user.workspace_id}_{datetime.utcnow().timestamp()}"
    
    # In production, store in database
    rule = {
        "id": rule_id,
        "workspace_id": current_user.workspace_id,
        "rule_type": rule_type,
        "pattern": pattern,
        "action": action.value,
        "platforms": platforms,
        "description": description,
        "created_by": str(current_user.id),
        "created_at": datetime.utcnow().isoformat(),
        "enabled": True
    }
    
    return {
        "status": "success",
        "data": rule
    }


async def _moderate_campaign_background(
    campaign_id: str,
    user_id: str,
    platform: str
):
    """Background task to moderate campaign content"""
    
    try:
        # Get database session
        from core.database import SessionLocal
        async with SessionLocal() as db:
            # Get all ads in campaign
            from sqlalchemy import select
            ads = await db.execute(
                select(Ad).where(Ad.campaign_id == campaign_id)
            )
            ads = ads.scalars().all()
            
            # Prepare items for bulk moderation
            items = []
            for ad in ads:
                # Add text content
                if ad.headline:
                    items.append({
                        "id": f"{ad.id}_headline",
                        "type": "text",
                        "content": ad.headline,
                        "content_type": "headline"
                    })
                if ad.description:
                    items.append({
                        "id": f"{ad.id}_description",
                        "type": "text",
                        "content": ad.description,
                        "content_type": "description"
                    })
                
                # Add images
                if hasattr(ad, 'images') and ad.images:
                    for idx, image_url in enumerate(ad.images):
                        items.append({
                            "id": f"{ad.id}_image_{idx}",
                            "type": "image",
                            "url": image_url
                        })
            
            # Moderate in batches
            batch_size = 20
            all_results = []
            
            for i in range(0, len(items), batch_size):
                batch = items[i:i + batch_size]
                results = await content_moderation_service.bulk_moderate(
                    items=batch,
                    platform=platform,
                    db=db
                )
                all_results.extend(results)
            
            # Update campaign with moderation results
            rejected_count = sum(1 for r in all_results if r.get("action") == ModerationAction.REJECT.value)
            flagged_count = sum(1 for r in all_results if r.get("action") == ModerationAction.FLAG_FOR_REVIEW.value)
            
            # Store results in cache for retrieval
            from core.cache import cache_service
            await cache_service.set(
                f"campaign_moderation:{campaign_id}",
                {
                    "completed_at": datetime.utcnow().isoformat(),
                    "total_items": len(all_results),
                    "rejected": rejected_count,
                    "flagged": flagged_count,
                    "results": all_results
                },
                ttl=86400  # 24 hours
            )
            
    except Exception as e:
        logger.error(f"Campaign moderation failed: {str(e)}")
        # Store error in cache
        from core.cache import cache_service
        await cache_service.set(
            f"campaign_moderation:{campaign_id}",
            {
                "error": str(e),
                "failed_at": datetime.utcnow().isoformat()
            },
            ttl=3600  # 1 hour
        )