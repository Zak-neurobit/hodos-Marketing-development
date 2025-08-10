"""
Business Profile API Endpoints
For business identity, branding, and values
"""

from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel, Field

from core.database import get_db
from core.security import get_current_active_user
from models import User, Workspace
from services.business_profile_service import BusinessProfileService
from models.business_profile import BusinessProfile, BrandIdentity, ServiceOffering, ClientPersona

router = APIRouter()


# Request/Response Models

class BusinessProfileCreate(BaseModel):
    """Create/update business profile"""
    business_name: str
    legal_name: Optional[str] = None
    industry: str
    sub_industry: Optional[str] = None
    years_in_business: Optional[int] = 0
    team_size: Optional[str] = None
    company_culture: Optional[str] = None


class MissionVisionRequest(BaseModel):
    """Request for mission/vision generation"""
    business_name: str
    industry: str
    services: List[str]
    values: List[str]
    target_audience: str
    goals: Optional[List[str]] = []


class BrandIdentityRequest(BaseModel):
    """Brand identity creation request"""
    brand_name: Optional[str] = None
    tagline: Optional[str] = None
    primary_color: Optional[str] = None
    secondary_color: Optional[str] = None
    primary_font: Optional[str] = None
    secondary_font: Optional[str] = None
    brand_personality: List[str] = []
    tone_of_voice: Optional[str] = None


class ServiceOfferingRequest(BaseModel):
    """Service offering request"""
    service_name: str
    service_category: Optional[str] = None
    description: str
    pricing_model: str = Field(..., regex="^(hourly|fixed|contingency|subscription|custom)$")
    price_range: Optional[Dict[str, Any]] = None
    key_features: List[str] = []
    benefits: List[str] = []
    is_primary: bool = False


class WizardStepRequest(BaseModel):
    """Branding wizard step data"""
    step: int
    data: Dict[str, Any]


# Business Profile Endpoints

@router.get("/profile")
async def get_business_profile(
    workspace_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get business profile for workspace"""
    
    result = await db.execute(
        select(BusinessProfile).where(BusinessProfile.workspace_id == workspace_id)
    )
    profile = result.scalar_one_or_none()
    
    if not profile:
        return {
            "profile": None,
            "completion": 0,
            "onboarding_completed": False,
            "needs_setup": True
        }
    
    # Get brand identity
    result = await db.execute(
        select(BrandIdentity).where(BrandIdentity.business_profile_id == profile.id)
    )
    brand = result.scalar_one_or_none()
    
    # Get services
    result = await db.execute(
        select(ServiceOffering)
        .where(ServiceOffering.business_profile_id == profile.id)
        .order_by(ServiceOffering.display_order)
    )
    services = result.scalars().all()
    
    # Get personas
    result = await db.execute(
        select(ClientPersona)
        .where(ClientPersona.business_profile_id == profile.id)
        .order_by(ClientPersona.is_primary.desc())
    )
    personas = result.scalars().all()
    
    return {
        "profile": {
            "id": str(profile.id),
            "business_name": profile.business_name,
            "industry": profile.industry,
            "sub_industry": profile.sub_industry,
            "mission_statement": profile.mission_statement,
            "vision_statement": profile.vision_statement,
            "core_values": profile.core_values,
            "unique_value_proposition": profile.unique_value_proposition,
            "service_standards": profile.service_standards,
            "target_audience": profile.target_audience,
            "key_differentiators": profile.key_differentiators,
            "profile_completion": profile.profile_completion,
            "onboarding_completed": profile.onboarding_completed
        },
        "brand": {
            "brand_name": brand.brand_name if brand else None,
            "tagline": brand.tagline if brand else None,
            "primary_color": brand.primary_color if brand else None,
            "secondary_color": brand.secondary_color if brand else None,
            "logo_url": brand.logo_url if brand else None,
            "brand_personality": brand.brand_personality if brand else []
        } if brand else None,
        "services": [
            {
                "id": str(s.id),
                "name": s.service_name,
                "category": s.service_category,
                "description": s.description,
                "pricing_model": s.pricing_model,
                "is_primary": s.is_primary
            }
            for s in services
        ],
        "personas": [
            {
                "id": str(p.id),
                "name": p.persona_name,
                "description": p.description,
                "is_primary": p.is_primary,
                "percentage_of_business": p.percentage_of_business
            }
            for p in personas
        ]
    }


@router.post("/profile")
async def create_or_update_profile(
    workspace_id: str,
    request: BusinessProfileCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Create or update business profile"""
    
    profile_data = request.dict(exclude_unset=True)
    
    async with BusinessProfileService() as service:
        profile = await service.create_or_update_profile(
            workspace_id=workspace_id,
            profile_data=profile_data,
            db=db
        )
    
    return {
        "profile_id": str(profile.id),
        "profile_completion": profile.profile_completion,
        "message": "Business profile updated successfully"
    }


# AI Generation Endpoints

@router.post("/generate/mission")
async def generate_mission_statement(
    request: MissionVisionRequest,
    current_user: User = Depends(get_current_active_user)
):
    """Generate mission statement suggestions using AI"""
    
    async with BusinessProfileService() as service:
        suggestions = await service.generate_mission_statement(
            business_name=request.business_name,
            industry=request.industry,
            services=request.services,
            values=request.values,
            target_audience=request.target_audience
        )
    
    return {
        "suggestions": suggestions,
        "tip": "Choose a mission that clearly states your purpose and resonates with your target audience."
    }


@router.post("/generate/vision")
async def generate_vision_statement(
    request: MissionVisionRequest,
    current_user: User = Depends(get_current_active_user)
):
    """Generate vision statement suggestions using AI"""
    
    async with BusinessProfileService() as service:
        suggestions = await service.generate_vision_statement(
            business_name=request.business_name,
            industry=request.industry,
            mission=request.values[0] if request.values else "",  # Use first value as mission proxy
            goals=request.goals
        )
    
    return {
        "suggestions": suggestions,
        "tip": "Select a vision that inspires and describes where you want your business to be in the future."
    }


@router.post("/generate/values")
async def generate_core_values(
    business_name: str,
    industry: str,
    company_culture: str,
    current_user: User = Depends(get_current_active_user)
):
    """Generate core values suggestions using AI"""
    
    async with BusinessProfileService() as service:
        values = await service.generate_core_values(
            business_name=business_name,
            industry=industry,
            company_culture=company_culture
        )
    
    return {
        "suggestions": values,
        "tip": "Choose 3-5 values that truly represent your company's beliefs and guide your decisions."
    }


@router.post("/generate/uvp")
async def generate_unique_value_proposition(
    business_name: str,
    industry: str,
    services: List[str],
    differentiators: List[str],
    target_audience: str,
    current_user: User = Depends(get_current_active_user)
):
    """Generate unique value proposition suggestions"""
    
    async with BusinessProfileService() as service:
        suggestions = await service.generate_unique_value_proposition(
            business_name=business_name,
            industry=industry,
            services=services,
            differentiators=differentiators,
            target_audience=target_audience
        )
    
    return {
        "suggestions": suggestions,
        "tip": "Choose a UVP that clearly communicates why customers should choose you over competitors."
    }


@router.post("/generate/tagline")
async def generate_tagline(
    business_name: str,
    industry: str,
    uvp: str,
    brand_personality: List[str],
    current_user: User = Depends(get_current_active_user)
):
    """Generate tagline suggestions"""
    
    async with BusinessProfileService() as service:
        suggestions = await service.generate_tagline(
            business_name=business_name,
            industry=industry,
            uvp=uvp,
            brand_personality=brand_personality
        )
    
    return {
        "suggestions": suggestions,
        "tip": "Select a tagline that's memorable, captures your essence, and differentiates your brand."
    }


# Brand Identity Endpoints

@router.post("/brand")
async def create_brand_identity(
    workspace_id: str,
    request: BrandIdentityRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Create or update brand identity"""
    
    # Get business profile
    result = await db.execute(
        select(BusinessProfile).where(BusinessProfile.workspace_id == workspace_id)
    )
    profile = result.scalar_one_or_none()
    
    if not profile:
        raise HTTPException(status_code=404, detail="Business profile not found")
    
    brand_data = request.dict(exclude_unset=True)
    
    async with BusinessProfileService() as service:
        brand = await service.create_brand_identity(
            business_profile_id=str(profile.id),
            brand_data=brand_data,
            db=db
        )
    
    return {
        "brand_id": str(brand.id),
        "message": "Brand identity updated successfully"
    }


@router.get("/brand/colors")
async def suggest_color_palettes(
    industry: str,
    brand_personality: List[str] = Query([]),
    current_user: User = Depends(get_current_active_user)
):
    """Get color palette suggestions"""
    
    async with BusinessProfileService() as service:
        palettes = await service.suggest_color_palette(
            industry=industry,
            brand_personality=brand_personality
        )
    
    return {
        "palettes": palettes,
        "tip": "Choose colors that reflect your brand personality and resonate with your target audience."
    }


@router.get("/brand/fonts")
async def suggest_font_combinations(
    industry: str,
    brand_personality: List[str] = Query([]),
    current_user: User = Depends(get_current_active_user)
):
    """Get font combination suggestions"""
    
    async with BusinessProfileService() as service:
        fonts = await service.suggest_fonts(
            industry=industry,
            brand_personality=brand_personality
        )
    
    return {
        "combinations": fonts,
        "tip": "Select fonts that are readable and convey your brand's personality effectively."
    }


# Service Offerings

@router.post("/services")
async def add_service_offering(
    workspace_id: str,
    request: ServiceOfferingRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Add service offering"""
    
    # Get business profile
    result = await db.execute(
        select(BusinessProfile).where(BusinessProfile.workspace_id == workspace_id)
    )
    profile = result.scalar_one_or_none()
    
    if not profile:
        raise HTTPException(status_code=404, detail="Business profile not found")
    
    service = ServiceOffering(
        business_profile_id=str(profile.id),
        **request.dict()
    )
    
    db.add(service)
    await db.commit()
    
    return {
        "service_id": str(service.id),
        "message": "Service offering added successfully"
    }


# Client Personas

@router.post("/personas/generate")
async def generate_client_personas(
    workspace_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Generate AI-powered client personas"""
    
    # Get business profile
    result = await db.execute(
        select(BusinessProfile).where(BusinessProfile.workspace_id == workspace_id)
    )
    profile = result.scalar_one_or_none()
    
    if not profile:
        raise HTTPException(status_code=404, detail="Business profile not found")
    
    # Get services
    result = await db.execute(
        select(ServiceOffering).where(ServiceOffering.business_profile_id == profile.id)
    )
    services = result.scalars().all()
    service_names = [s.service_name for s in services]
    
    async with BusinessProfileService() as service:
        personas = await service.generate_client_personas(
            business_profile_id=str(profile.id),
            industry=profile.industry,
            services=service_names,
            db=db
        )
    
    return {
        "personas": [
            {
                "id": str(p.id),
                "name": p.persona_name,
                "description": p.description,
                "demographics": {
                    "age_range": p.age_range,
                    "income_range": p.income_range
                },
                "goals": p.goals,
                "challenges": p.challenges,
                "decision_factors": p.decision_factors,
                "is_primary": p.is_primary
            }
            for p in personas
        ],
        "message": f"Generated {len(personas)} client personas"
    }


# Industry Templates

@router.get("/templates")
async def get_industry_templates(
    industry: Optional[str] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get available industry templates"""
    
    from models.business_profile import IndustryTemplate
    
    query = select(IndustryTemplate).where(IndustryTemplate.is_active == True)
    
    if industry:
        query = query.where(IndustryTemplate.industry == industry)
    
    result = await db.execute(query)
    templates = result.scalars().all()
    
    return {
        "templates": [
            {
                "id": str(t.id),
                "industry": t.industry,
                "sub_industry": t.sub_industry,
                "name": t.template_name,
                "description": t.description,
                "preview": {
                    "mission": t.mission_template[:100] + "..." if t.mission_template else None,
                    "values_count": len(t.values_template) if t.values_template else 0,
                    "services_count": len(t.suggested_services) if t.suggested_services else 0
                }
            }
            for t in templates
        ]
    }


@router.post("/templates/{template_id}/apply")
async def apply_industry_template(
    template_id: str,
    workspace_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Apply industry template to workspace"""
    
    async with BusinessProfileService() as service:
        profile = await service.apply_industry_template(
            workspace_id=workspace_id,
            template_id=template_id,
            db=db
        )
    
    return {
        "profile_id": str(profile.id),
        "message": "Industry template applied successfully",
        "profile_completion": profile.profile_completion
    }


# Branding Wizard

@router.post("/wizard/step")
async def update_wizard_step(
    workspace_id: str,
    request: WizardStepRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Update branding wizard progress"""
    
    async with BusinessProfileService() as service:
        progress = await service.update_wizard_progress(
            workspace_id=workspace_id,
            step=request.step,
            step_data=request.data,
            db=db
        )
    
    return {
        "current_step": progress.current_step,
        "total_steps": progress.total_steps,
        "completed_steps": progress.completed_steps,
        "status": progress.status,
        "next_step": progress.current_step + 1 if progress.current_step < progress.total_steps else None
    }


@router.get("/wizard/progress")
async def get_wizard_progress(
    workspace_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get branding wizard progress"""
    
    from models.business_profile import BrandingWizardProgress
    
    result = await db.execute(
        select(BrandingWizardProgress).where(
            BrandingWizardProgress.workspace_id == workspace_id
        )
    )
    progress = result.scalar_one_or_none()
    
    if not progress:
        return {
            "current_step": 0,
            "total_steps": 10,
            "completed_steps": [],
            "status": "not_started"
        }
    
    return {
        "current_step": progress.current_step,
        "total_steps": progress.total_steps,
        "completed_steps": progress.completed_steps,
        "status": progress.status,
        "step_data": progress.step_data
    }


# Dashboard

@router.get("/dashboard")
async def get_branding_dashboard(
    workspace_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get complete branding dashboard"""
    
    # Get profile
    result = await db.execute(
        select(BusinessProfile).where(BusinessProfile.workspace_id == workspace_id)
    )
    profile = result.scalar_one_or_none()
    
    if not profile:
        return {
            "needs_onboarding": True,
            "profile_exists": False,
            "recommended_action": "Start the branding wizard to define your business identity"
        }
    
    # Check what's missing
    missing_elements = []
    
    if not profile.mission_statement:
        missing_elements.append("Mission Statement")
    if not profile.vision_statement:
        missing_elements.append("Vision Statement")
    if not profile.core_values:
        missing_elements.append("Core Values")
    if not profile.unique_value_proposition:
        missing_elements.append("Unique Value Proposition")
    
    # Get brand
    result = await db.execute(
        select(BrandIdentity).where(BrandIdentity.business_profile_id == profile.id)
    )
    brand = result.scalar_one_or_none()
    
    if not brand or not brand.primary_color:
        missing_elements.append("Brand Colors")
    if not brand or not brand.tagline:
        missing_elements.append("Tagline")
    
    return {
        "profile_completion": profile.profile_completion,
        "onboarding_completed": profile.onboarding_completed,
        "missing_elements": missing_elements,
        "quick_wins": [
            {
                "action": "Generate Mission Statement",
                "time": "2 minutes",
                "impact": "High",
                "endpoint": "/api/v1/business-profile/generate/mission"
            },
            {
                "action": "Define Core Values",
                "time": "5 minutes",
                "impact": "High",
                "endpoint": "/api/v1/business-profile/generate/values"
            },
            {
                "action": "Create Brand Colors",
                "time": "3 minutes",
                "impact": "Medium",
                "endpoint": "/api/v1/business-profile/brand/colors"
            }
        ] if missing_elements else [],
        "next_steps": [
            "Complete your business profile" if profile.profile_completion < 100 else None,
            "Generate client personas" if profile.profile_completion >= 80 else None,
            "Set up your first SEO project" if profile.onboarding_completed else None
        ]
    }