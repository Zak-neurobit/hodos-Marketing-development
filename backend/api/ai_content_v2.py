from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from enum import Enum
import json
from loguru import logger

from core.database import get_db
from models import User
from services.content_generation import (
    ContentGenerationService, 
    ContentType, 
    Platform, 
    ToneOfVoice
)
from services.image_generation import (
    ImageGenerationService,
    ImageStyle,
    ImageSize
)
from .auth import get_current_user

router = APIRouter()

# Initialize services
content_service = ContentGenerationService()
image_service = ImageGenerationService()


class AdCopyRequest(BaseModel):
    product_name: str
    product_description: str
    target_audience: str
    platform: Platform
    tone: ToneOfVoice
    keywords: Optional[List[str]] = None
    call_to_action: Optional[str] = None
    special_offer: Optional[str] = None
    brand_voice_examples: Optional[List[str]] = None


class EmailCopyRequest(BaseModel):
    campaign_type: str = Field(..., description="welcome, promotional, newsletter, etc.")
    product_info: str
    target_audience: str
    tone: ToneOfVoice
    personalization_fields: Optional[List[str]] = None


class SocialPostsRequest(BaseModel):
    topic: str
    brand_info: str
    platforms: List[Platform]
    tone: ToneOfVoice
    post_count: int = Field(5, ge=1, le=20)
    include_hashtags: bool = True


class OptimizeCopyRequest(BaseModel):
    original_copy: str
    platform: Platform
    performance_data: Optional[Dict[str, float]] = None
    optimization_goal: str = "increase_ctr"


class ImageGenerationRequest(BaseModel):
    prompt: str
    style: ImageStyle
    size: ImageSize
    brand_colors: Optional[List[str]] = None
    avoid_elements: Optional[List[str]] = None
    enhance_prompt: bool = True


class TextOverlayRequest(BaseModel):
    image_data: str = Field(..., description="Base64 encoded image")
    text: str
    position: str = Field("center", pattern="^(center|top|bottom|custom)$")
    font_size: int = Field(48, ge=12, le=200)
    color: str = "#FFFFFF"
    background_color: Optional[str] = None


class MemeGenerationRequest(BaseModel):
    template_name: str
    top_text: str
    bottom_text: str
    brand_watermark: Optional[str] = None


@router.post("/generate/ad-copy")
async def generate_ad_copy(
    request: AdCopyRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Generate platform-specific ad copy with AI"""
    
    try:
        result = await content_service.generate_ad_copy(
            product_name=request.product_name,
            product_description=request.product_description,
            target_audience=request.target_audience,
            platform=request.platform,
            tone=request.tone,
            keywords=request.keywords,
            call_to_action=request.call_to_action,
            special_offer=request.special_offer,
            brand_voice_examples=request.brand_voice_examples
        )
        
        # Save to database for history/analytics
        from models import AIContent, ContentType, ContentStatus
        
        ai_content = AIContent(
            workspace_id=current_user.workspace_id if hasattr(current_user, 'workspace_id') else None,
            created_by=current_user.id,
            content_type=ContentType.AD_COPY,
            platform=request.platform,
            status=ContentStatus.GENERATED,
            prompt_data={
                "product_name": request.product_name,
                "product_description": request.product_description,
                "target_audience": request.target_audience,
                "tone": request.tone,
                "keywords": request.keywords,
                "call_to_action": request.call_to_action
            },
            generated_content=result,
            metadata={
                "ai_model": result.get("model_used", "gpt-4"),
                "generation_time": result.get("generation_time", 0),
                "token_count": result.get("token_count", 0)
            }
        )
        
        db.add(ai_content)
        await db.commit()
        await db.refresh(ai_content)
        
        # Add content ID to result
        result["content_id"] = str(ai_content.id)
        
        return result
        
    except Exception as e:
        logger.error(f"Error in generate_ad_copy: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/generate/email")
async def generate_email_copy(
    request: EmailCopyRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Generate email marketing copy"""
    
    try:
        result = await content_service.generate_email_copy(
            campaign_type=request.campaign_type,
            product_info=request.product_info,
            target_audience=request.target_audience,
            tone=request.tone,
            personalization_fields=request.personalization_fields
        )
        
        # Save to database
        from models import AIContent, ContentType, ContentStatus
        
        ai_content = AIContent(
            workspace_id=current_user.workspace_id if hasattr(current_user, 'workspace_id') else None,
            created_by=current_user.id,
            content_type=ContentType.EMAIL,
            platform="email",
            status=ContentStatus.GENERATED,
            prompt_data={
                "campaign_type": request.campaign_type,
                "product_info": request.product_info,
                "target_audience": request.target_audience,
                "tone": request.tone
            },
            generated_content=result,
            metadata={
                "ai_model": result.get("model_used", "gpt-4"),
                "generation_time": result.get("generation_time", 0),
                "has_personalization": bool(request.personalization_fields)
            }
        )
        
        db.add(ai_content)
        await db.commit()
        await db.refresh(ai_content)
        
        result["content_id"] = str(ai_content.id)
        
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/generate/social-posts")
async def generate_social_posts(
    request: SocialPostsRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Generate multiple social media posts for content calendar"""
    
    try:
        result = await content_service.generate_social_posts(
            topic=request.topic,
            brand_info=request.brand_info,
            platforms=request.platforms,
            tone=request.tone,
            post_count=request.post_count,
            include_hashtags=request.include_hashtags
        )
        
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/optimize/copy")
async def optimize_copy(
    request: OptimizeCopyRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Optimize existing ad copy based on performance"""
    
    try:
        result = await content_service.optimize_existing_copy(
            original_copy=request.original_copy,
            platform=request.platform,
            performance_data=request.performance_data,
            optimization_goal=request.optimization_goal
        )
        
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/generate/image")
async def generate_image(
    request: ImageGenerationRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Generate AI-powered images for marketing"""
    
    try:
        result = await image_service.generate_image(
            prompt=request.prompt,
            style=request.style,
            size=request.size,
            brand_colors=request.brand_colors,
            avoid_elements=request.avoid_elements,
            enhance_prompt=request.enhance_prompt
        )
        
        # Save image metadata to database
        from models import AIContent, ContentType, ContentStatus
        
        ai_content = AIContent(
            workspace_id=current_user.workspace_id if hasattr(current_user, 'workspace_id') else None,
            created_by=current_user.id,
            content_type=ContentType.IMAGE,
            platform="all",  # Images can be used across platforms
            status=ContentStatus.GENERATED,
            prompt_data={
                "prompt": request.prompt,
                "style": request.style,
                "size": request.size,
                "brand_colors": request.brand_colors,
                "avoid_elements": request.avoid_elements
            },
            generated_content={
                "image_url": result.get("image_url"),
                "image_data": result.get("image_data"),
                "thumbnail_url": result.get("thumbnail_url")
            },
            metadata={
                "prompt_used": result["prompt_used"],
                "style": result["style"],
                "size": result["final_size"],
                "ai_model": result.get("model", "dall-e-3"),
                "generation_time": result.get("generation_time", 0)
            }
        )
        
        db.add(ai_content)
        await db.commit()
        await db.refresh(ai_content)
        
        return {
            "image": result["image_data"],
            "metadata": {
                "prompt_used": result["prompt_used"],
                "style": result["style"],
                "size": result["final_size"],
                "generated_at": result["generated_at"]
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/image/add-text")
async def add_text_to_image(
    request: TextOverlayRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, str]:
    """Add text overlay to an image"""
    
    try:
        result = await image_service.add_text_overlay(
            image_data=request.image_data,
            text=request.text,
            position=request.position,
            font_size=request.font_size,
            color=request.color,
            background_color=request.background_color
        )
        
        return {"image": result}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/generate/meme")
async def generate_meme(
    request: MemeGenerationRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, str]:
    """Generate memes for social media marketing"""
    
    try:
        result = await image_service.generate_meme(
            template_name=request.template_name,
            top_text=request.top_text,
            bottom_text=request.bottom_text,
            brand_watermark=request.brand_watermark
        )
        
        return {"image": result}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/image/optimize-platform")
async def optimize_image_for_platform(
    platform: str,
    image_data: str,
    add_safe_zones: bool = True,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Optimize image for specific platform requirements"""
    
    try:
        result = await image_service.optimize_for_platform(
            image_data=image_data,
            platform=platform,
            add_safe_zones=add_safe_zones
        )
        
        return {
            "optimized_versions": result,
            "platform": platform
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/templates/ad-copy")
async def get_ad_copy_templates(
    platform: Optional[Platform] = None,
    current_user: User = Depends(get_current_user)
) -> Dict[str, Any]:
    """Get ad copy templates and best practices"""
    
    templates = {
        "facebook": {
            "best_practices": [
                "Lead with value proposition",
                "Use social proof",
                "Include clear CTA",
                "Keep primary text under 125 characters"
            ],
            "templates": [
                {
                    "name": "Problem-Solution",
                    "structure": "Struggling with [problem]? [Product] helps you [benefit] in just [timeframe]."
                },
                {
                    "name": "Social Proof",
                    "structure": "Join [number] happy customers who [achievement] with [product]."
                }
            ]
        },
        "google": {
            "best_practices": [
                "Include keywords in headlines",
                "Highlight unique value",
                "Use numbers and specifics",
                "Test multiple headlines"
            ],
            "templates": [
                {
                    "name": "Benefit-Focused",
                    "headlines": ["Get [Benefit] Today", "[Product] - [Key Feature]", "Save [Amount] on [Product]"]
                }
            ]
        }
    }
    
    if platform:
        return templates.get(platform.value, {})
    return templates


@router.get("/content-history")
async def get_content_history(
    content_type: Optional[ContentType] = None,
    limit: int = 20,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> List[Dict[str, Any]]:
    """Get user's content generation history"""
    
    # Query content history from database
    from models import AIContent
    from sqlalchemy import desc
    
    query = select(AIContent).where(
        AIContent.created_by == current_user.id
    )
    
    if content_type:
        query = query.where(AIContent.content_type == content_type)
    
    query = query.order_by(desc(AIContent.created_at)).limit(limit)
    
    result = await db.execute(query)
    content_items = result.scalars().all()
    
    history = []
    for item in content_items:
        # Extract preview based on content type
        preview = ""
        if item.content_type == ContentType.AD_COPY:
            content = item.generated_content
            if isinstance(content, dict):
                # Get first variation's headline
                variations = content.get("variations", [])
                if variations and len(variations) > 0:
                    preview = variations[0].get("headline", "")
        elif item.content_type == ContentType.EMAIL:
            content = item.generated_content
            if isinstance(content, dict):
                preview = content.get("subject_line", "")
        elif item.content_type == ContentType.IMAGE:
            preview = item.prompt_data.get("prompt", "")[:100] + "..."
        
        history.append({
            "id": str(item.id),
            "content_type": item.content_type.value,
            "platform": item.platform,
            "created_at": item.created_at.isoformat(),
            "preview": preview,
            "status": item.status.value,
            "metadata": item.metadata
        })
    
    return history