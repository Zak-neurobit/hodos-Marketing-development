from typing import List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
import asyncio

from core.database import get_db
from models import User, AIContent, ContentType, ContentStatus
from services.ai_generator import AIContentGenerator
from .auth import get_current_user

router = APIRouter()
ai_generator = AIContentGenerator()


class AdCopyRequest(BaseModel):
    brand_name: str
    product_description: str
    target_audience: str
    platform: str
    tone: Optional[str] = "professional"
    variations: int = 3
    call_to_action: Optional[str] = None


class ImageGenerationRequest(BaseModel):
    prompt: str
    style: Optional[str] = "photorealistic"
    aspect_ratio: Optional[str] = "1:1"
    variations: int = 1


class ContentResponse(BaseModel):
    id: str
    type: ContentType
    status: ContentStatus
    output: dict
    variations: List[dict]


@router.post("/generate/ad-copy", response_model=ContentResponse)
async def generate_ad_copy(
    request: AdCopyRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    # Create AI content record
    ai_content = AIContent(
        workspace_id=current_user.owned_workspaces[0].id,  # TODO: Handle workspace selection
        type=ContentType.AD_COPY,
        status=ContentStatus.GENERATING,
        prompt=f"Brand: {request.brand_name}, Product: {request.product_description}, Audience: {request.target_audience}",
        parameters=request.dict()
    )
    db.add(ai_content)
    await db.commit()
    
    try:
        # Generate ad copy
        result = await ai_generator.generate_ad_copy(request)
        
        # Update record
        ai_content.status = ContentStatus.COMPLETED
        ai_content.output = result["primary"]
        ai_content.variations = result["variations"]
        await db.commit()
        
        return ContentResponse(
            id=str(ai_content.id),
            type=ai_content.type,
            status=ai_content.status,
            output=ai_content.output,
            variations=ai_content.variations
        )
    except Exception as e:
        ai_content.status = ContentStatus.FAILED
        await db.commit()
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/generate/image", response_model=ContentResponse)
async def generate_image(
    request: ImageGenerationRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    # Create AI content record
    ai_content = AIContent(
        workspace_id=current_user.owned_workspaces[0].id,
        type=ContentType.IMAGE,
        status=ContentStatus.GENERATING,
        prompt=request.prompt,
        parameters=request.dict()
    )
    db.add(ai_content)
    await db.commit()
    
    try:
        # Generate images
        result = await ai_generator.generate_images(request)
        
        # Update record
        ai_content.status = ContentStatus.COMPLETED
        ai_content.output = result["images"][0] if result["images"] else {}
        ai_content.variations = result["images"][1:] if len(result["images"]) > 1 else []
        await db.commit()
        
        return ContentResponse(
            id=str(ai_content.id),
            type=ai_content.type,
            status=ai_content.status,
            output=ai_content.output,
            variations=ai_content.variations
        )
    except Exception as e:
        ai_content.status = ContentStatus.FAILED
        await db.commit()
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/content/{content_id}", response_model=ContentResponse)
async def get_content(
    content_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(AIContent).where(AIContent.id == content_id)
    )
    content = result.scalar_one_or_none()
    
    if not content:
        raise HTTPException(status_code=404, detail="Content not found")
    
    return ContentResponse(
        id=str(content.id),
        type=content.type,
        status=content.status,
        output=content.output,
        variations=content.variations
    )


@router.get("/content", response_model=List[ContentResponse])
async def list_content(
    content_type: Optional[ContentType] = None,
    limit: int = 10,
    offset: int = 0,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    query = select(AIContent).where(
        AIContent.workspace_id == current_user.owned_workspaces[0].id
    )
    
    if content_type:
        query = query.where(AIContent.type == content_type)
    
    query = query.limit(limit).offset(offset).order_by(AIContent.created_at.desc())
    
    result = await db.execute(query)
    contents = result.scalars().all()
    
    return [
        ContentResponse(
            id=str(content.id),
            type=content.type,
            status=content.status,
            output=content.output,
            variations=content.variations
        )
        for content in contents
    ]