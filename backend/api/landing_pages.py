"""
Landing Pages API Endpoints
Revolutionary AI-powered page builder that exceeds all competitors
"""

from typing import List, Optional, Dict, Any
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_
from pydantic import BaseModel, Field
import uuid

from core.database import get_db
from core.security import get_current_active_user
from models import User, Workspace, BusinessProfile
from services.landing_page_service import LandingPageService
from models.landing_pages import (
    LandingPage, PageTemplate, PageComponent, PageForm,
    FormSubmission, PageConversion, DynamicContent,
    PageType, PageStatus, ComponentType
)

router = APIRouter()


# Request/Response Models

class PageGenerate(BaseModel):
    """Generate AI-powered landing page"""
    page_goal: str = Field(..., description="Primary goal: leads, sales, appointments, etc.")
    target_audience: str = Field(..., description="Target audience description")
    page_type: PageType = PageType.LEAD_CAPTURE
    industry_specific: bool = True
    include_form: bool = True
    tone: str = "professional"
    urgency_level: str = "medium"  # low, medium, high
    

class PageCreate(BaseModel):
    """Create landing page from AI generation"""
    name: str
    slug: str
    page_type: PageType = PageType.LEAD_CAPTURE
    ai_generated: bool = True
    components: List[Dict[str, Any]]
    template_id: Optional[str] = None
    

class ComponentGenerate(BaseModel):
    """Generate individual component"""
    component_type: ComponentType
    context: Dict[str, Any]
    variation_count: int = 1
    

class FormCreate(BaseModel):
    """Create smart form"""
    name: str
    form_type: str = "contact"
    fields: List[Dict[str, Any]]
    smart_fields: bool = True
    integration_type: Optional[str] = None
    integration_config: Optional[Dict[str, Any]] = {}
    

class ABTestCreate(BaseModel):
    """Create A/B test"""
    test_elements: List[str] = ["headline", "cta", "form"]
    traffic_split: int = 50  # Percentage for variant
    duration_days: Optional[int] = None
    

class PersonalizationRule(BaseModel):
    """Create personalization rule"""
    name: str
    description: Optional[str] = None
    targeting_rules: Dict[str, Any]
    content_variations: Dict[str, Any]
    priority: int = 0
    

class PageOptimization(BaseModel):
    """Request page optimization"""
    optimization_type: str = "all"  # conversion, speed, mobile, all
    aggressive: bool = False  # More dramatic changes if true


# AI Page Generation

@router.post("/generate")
async def generate_landing_page(
    workspace_id: str,
    request: PageGenerate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Generate complete landing page with AI"""
    
    # Get business profile
    result = await db.execute(
        select(BusinessProfile).where(BusinessProfile.workspace_id == workspace_id)
    )
    profile = result.scalar_one_or_none()
    
    if not profile:
        # Fallback to workspace info
        result = await db.execute(
            select(Workspace).where(Workspace.id == workspace_id)
        )
        workspace = result.scalar_one_or_none()
        business_profile = {
            "name": workspace.name,
            "industry": "general",
            "uvp": ""
        }
    else:
        business_profile = {
            "name": profile.business_name,
            "industry": profile.industry,
            "uvp": profile.unique_value_proposition or "",
            "target_market": profile.target_market or ""
        }
    
    # Generate with AI
    service = LandingPageService()
    page_structure = await service.generate_landing_page(
        business_profile=business_profile,
        page_goal=request.page_goal,
        target_audience=request.target_audience,
        page_type=request.page_type,
        industry_specific=request.industry_specific
    )
    
    # Add form component if requested
    if request.include_form:
        form_component = await service.generate_component(
            ComponentType.FORM,
            {
                "goal": request.page_goal,
                "audience": request.target_audience,
                "urgency": request.urgency_level
            },
            business_profile["industry"]
        )
        page_structure["components"].append(form_component)
    
    # Add urgency elements based on level
    if request.urgency_level == "high":
        countdown_component = await service.generate_component(
            ComponentType.COUNTDOWN,
            {
                "offer": page_structure.get("offer", "limited time"),
                "deadline_hours": 48
            },
            business_profile["industry"]
        )
        page_structure["components"].append(countdown_component)
    
    return {
        "page_structure": page_structure,
        "optimization_score": page_structure.get("ai_optimization_score", 0),
        "industry_optimizations": page_structure.get("industry_specific", {}),
        "next_steps": [
            "Review and customize the generated content",
            "Set up integrations (analytics, CRM, etc.)",
            "Configure A/B testing variants",
            "Publish to your domain"
        ]
    }


@router.post("/pages")
async def create_landing_page(
    workspace_id: str,
    request: PageCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Create landing page from generated structure"""
    
    # Validate unique slug
    result = await db.execute(
        select(LandingPage).where(LandingPage.slug == request.slug)
    )
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Slug already exists")
    
    # Create page
    page = LandingPage(
        workspace_id=workspace_id,
        name=request.name,
        slug=request.slug,
        page_type=request.page_type,
        ai_generated=request.ai_generated,
        components=request.components,
        template_id=request.template_id,
        status=PageStatus.DRAFT,
        ai_optimization_score=85.0  # Default high score for AI-generated
    )
    
    db.add(page)
    await db.commit()
    
    return {
        "page_id": str(page.id),
        "slug": page.slug,
        "preview_url": f"https://preview.hodos.ai/{page.slug}",
        "edit_url": f"https://app.hodos.ai/pages/{page.id}/edit",
        "status": page.status,
        "message": "Landing page created successfully"
    }


@router.get("/pages")
async def get_landing_pages(
    workspace_id: str,
    page_type: Optional[PageType] = None,
    status: Optional[PageStatus] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get all landing pages"""
    
    query = select(LandingPage).where(LandingPage.workspace_id == workspace_id)
    
    if page_type:
        query = query.where(LandingPage.page_type == page_type)
    if status:
        query = query.where(LandingPage.status == status)
    
    result = await db.execute(query.order_by(LandingPage.created_at.desc()))
    pages = result.scalars().all()
    
    return {
        "pages": [
            {
                "id": str(p.id),
                "name": p.name,
                "slug": p.slug,
                "page_type": p.page_type,
                "status": p.status,
                "ai_generated": p.ai_generated,
                "optimization_score": p.ai_optimization_score,
                "conversion_rate": p.conversion_rate,
                "views": p.views,
                "published_url": p.published_url,
                "created_at": p.created_at
            }
            for p in pages
        ],
        "total": len(pages),
        "stats": {
            "published": len([p for p in pages if p.status == PageStatus.PUBLISHED]),
            "drafts": len([p for p in pages if p.status == PageStatus.DRAFT]),
            "ab_testing": len([p for p in pages if p.status == PageStatus.AB_TESTING]),
            "avg_conversion": sum(p.conversion_rate for p in pages) / len(pages) if pages else 0
        }
    }


@router.get("/pages/{page_id}")
async def get_landing_page(
    page_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get landing page details"""
    
    result = await db.execute(
        select(LandingPage).where(LandingPage.id == page_id)
    )
    page = result.scalar_one_or_none()
    
    if not page:
        raise HTTPException(status_code=404, detail="Page not found")
    
    # Get forms
    forms_result = await db.execute(
        select(PageForm).where(PageForm.page_id == page_id)
    )
    forms = forms_result.scalars().all()
    
    # Get conversion data
    conversions_result = await db.execute(
        select(PageConversion).where(PageConversion.page_id == page_id)
    )
    conversions = conversions_result.scalars().all()
    
    return {
        "page": {
            "id": str(page.id),
            "name": page.name,
            "slug": page.slug,
            "page_type": page.page_type,
            "status": page.status,
            "components": page.components,
            "ai_optimization_score": page.ai_optimization_score,
            "ai_suggestions": page.ai_suggestions,
            "performance": {
                "views": page.views,
                "unique_views": page.unique_views,
                "conversions": page.conversions,
                "conversion_rate": page.conversion_rate,
                "bounce_rate": page.bounce_rate,
                "avg_time_on_page": page.avg_time_on_page
            },
            "forms": [
                {
                    "id": str(f.id),
                    "name": f.name,
                    "submissions": f.submissions,
                    "completion_rate": f.completion_rate
                }
                for f in forms
            ],
            "recent_conversions": len(conversions),
            "published_url": page.published_url,
            "created_at": page.created_at,
            "updated_at": page.updated_at
        }
    }


# Component Management

@router.post("/components/generate")
async def generate_component(
    workspace_id: str,
    request: ComponentGenerate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Generate AI-optimized component"""
    
    # Get business profile for context
    result = await db.execute(
        select(BusinessProfile).where(BusinessProfile.workspace_id == workspace_id)
    )
    profile = result.scalar_one_or_none()
    industry = profile.industry if profile else "general"
    
    service = LandingPageService()
    
    components = []
    for i in range(request.variation_count):
        component = await service.generate_component(
            component_type=request.component_type,
            context=request.context,
            industry=industry
        )
        components.append(component)
    
    return {
        "components": components,
        "component_type": request.component_type.value,
        "variations": len(components),
        "optimization_tips": {
            ComponentType.HERO: "Test different headlines and value propositions",
            ComponentType.FORM: "Minimize fields and use progressive disclosure",
            ComponentType.CTA: "Use action words and create urgency",
            ComponentType.TESTIMONIAL: "Include specific results and full names",
            ComponentType.FAQ: "Address objections and build trust"
        }.get(request.component_type, "A/B test different variations")
    }


# Forms

@router.post("/pages/{page_id}/forms")
async def create_form(
    page_id: str,
    request: FormCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Create smart form for landing page"""
    
    # Verify page exists
    result = await db.execute(
        select(LandingPage).where(LandingPage.id == page_id)
    )
    page = result.scalar_one_or_none()
    
    if not page:
        raise HTTPException(status_code=404, detail="Page not found")
    
    # Create form
    form = PageForm(
        page_id=page_id,
        name=request.name,
        form_type=request.form_type,
        fields=request.fields,
        smart_fields=request.smart_fields,
        integration_type=request.integration_type,
        integration_config=request.integration_config
    )
    
    # Set smart defaults
    if request.smart_fields:
        form.field_optimization = {
            "order": "optimized",  # AI-optimized field order
            "progressive": True,   # Show fields progressively
            "smart_defaults": True # Intelligent default values
        }
    
    db.add(form)
    await db.commit()
    
    return {
        "form_id": str(form.id),
        "page_id": str(page_id),
        "fields_count": len(request.fields),
        "smart_features": {
            "auto_complete": form.auto_complete_enabled,
            "progressive_disclosure": form.smart_fields,
            "real_time_validation": True,
            "field_optimization": bool(form.field_optimization)
        },
        "message": "Form created successfully"
    }


@router.get("/forms/{form_id}/submissions")
async def get_form_submissions(
    form_id: str,
    limit: int = Query(50, le=100),
    offset: int = Query(0),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get form submissions with lead scoring"""
    
    # Get form
    result = await db.execute(
        select(PageForm).where(PageForm.id == form_id)
    )
    form = result.scalar_one_or_none()
    
    if not form:
        raise HTTPException(status_code=404, detail="Form not found")
    
    # Get submissions
    submissions_result = await db.execute(
        select(FormSubmission)
        .where(FormSubmission.form_id == form_id)
        .order_by(FormSubmission.submitted_at.desc())
        .limit(limit)
        .offset(offset)
    )
    submissions = submissions_result.scalars().all()
    
    return {
        "form": {
            "id": str(form.id),
            "name": form.name,
            "total_submissions": form.submissions,
            "completion_rate": form.completion_rate,
            "avg_completion_time": form.avg_completion_time
        },
        "submissions": [
            {
                "id": str(s.id),
                "form_data": s.form_data,
                "lead_score": s.lead_score,
                "lead_temperature": s.lead_temperature,
                "source": {
                    "referrer": s.referrer,
                    "utm_source": s.utm_source,
                    "utm_campaign": s.utm_campaign
                },
                "device": s.device_type,
                "location": f"{s.city}, {s.country}" if s.city else s.country,
                "submitted_at": s.submitted_at
            }
            for s in submissions
        ],
        "total": form.submissions,
        "high_value_leads": len([s for s in submissions if s.lead_score and s.lead_score > 70])
    }


# A/B Testing

@router.post("/pages/{page_id}/ab-test")
async def create_ab_test(
    page_id: str,
    request: ABTestCreate,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Create A/B test variants with AI"""
    
    service = LandingPageService()
    
    # Create variants
    variants = await service.create_ab_test_variants(
        original_page_id=page_id,
        test_elements=request.test_elements,
        db=db
    )
    
    # Update original page status
    result = await db.execute(
        select(LandingPage).where(LandingPage.id == page_id)
    )
    page = result.scalar_one_or_none()
    
    if page:
        page.status = PageStatus.AB_TESTING
        page.traffic_percentage = request.traffic_split
        await db.commit()
    
    return {
        "test_id": str(uuid.uuid4()),
        "original_page_id": page_id,
        "variants": variants,
        "traffic_split": {
            "control": request.traffic_split,
            "variants": 100 - request.traffic_split
        },
        "duration": f"{request.duration_days} days" if request.duration_days else "Until statistical significance",
        "expected_completion": "7-14 days based on traffic",
        "message": "A/B test created successfully"
    }


@router.get("/pages/{page_id}/ab-test/results")
async def get_ab_test_results(
    page_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get A/B test results and recommendations"""
    
    # Get original page and variants
    result = await db.execute(
        select(LandingPage).where(
            or_(
                LandingPage.id == page_id,
                LandingPage.parent_page_id == page_id
            )
        )
    )
    pages = result.scalars().all()
    
    if not pages:
        raise HTTPException(status_code=404, detail="Test not found")
    
    # Calculate results
    original = next(p for p in pages if str(p.id) == page_id)
    variants = [p for p in pages if p.parent_page_id == page_id]
    
    results = {
        "test_id": page_id,
        "status": "active" if original.status == PageStatus.AB_TESTING else "completed",
        "duration_days": 14,  # Would calculate from start date
        "visitors": {
            "control": original.views,
            "total": sum(p.views for p in pages)
        },
        "results": {
            "control": {
                "name": "Original",
                "views": original.views,
                "conversions": original.conversions,
                "conversion_rate": original.conversion_rate,
                "confidence": 0.0
            }
        },
        "winner": None,
        "recommendations": []
    }
    
    # Add variant results
    for i, variant in enumerate(variants):
        variant_name = variant.variant_name or f"Variant {i+1}"
        
        # Calculate statistical significance (simplified)
        confidence = 95.0 if variant.conversion_rate > original.conversion_rate * 1.1 else 75.0
        
        results["results"][variant_name] = {
            "name": variant_name,
            "views": variant.views,
            "conversions": variant.conversions,
            "conversion_rate": variant.conversion_rate,
            "lift": ((variant.conversion_rate - original.conversion_rate) / original.conversion_rate * 100) if original.conversion_rate > 0 else 0,
            "confidence": confidence
        }
        
        # Determine winner
        if confidence >= 95 and variant.conversion_rate > original.conversion_rate:
            results["winner"] = variant_name
            results["recommendations"].append(f"Implement {variant_name} - it shows {results['results'][variant_name]['lift']:.1f}% lift")
    
    if not results["winner"]:
        results["recommendations"].append("Continue test for statistical significance")
    
    return results


# Optimization

@router.post("/pages/{page_id}/analyze")
async def analyze_page_performance(
    page_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Analyze page performance with AI recommendations"""
    
    service = LandingPageService()
    
    analysis = await service.analyze_page_performance(
        page_id=page_id,
        db=db
    )
    
    return analysis


@router.post("/pages/{page_id}/optimize")
async def optimize_landing_page(
    page_id: str,
    request: PageOptimization,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Apply AI-powered optimizations"""
    
    service = LandingPageService()
    
    optimizations = {}
    
    if request.optimization_type in ["all", "mobile"]:
        optimizations["mobile"] = await service.optimize_for_mobile(page_id, db)
    
    if request.optimization_type in ["all", "speed"]:
        optimizations["speed"] = await service.optimize_page_speed(page_id, db)
    
    if request.optimization_type in ["all", "conversion"]:
        # Get current analysis
        analysis = await service.analyze_page_performance(page_id, db)
        optimizations["conversion"] = {
            "recommendations": analysis["ai_recommendations"],
            "expected_impact": "10-25% conversion lift",
            "implementation_priority": "high"
        }
    
    # Update optimization score
    result = await db.execute(
        select(LandingPage).where(LandingPage.id == page_id)
    )
    page = result.scalar_one_or_none()
    
    if page:
        page.ai_optimization_score = min(page.ai_optimization_score + 10, 100)
        page.ai_suggestions = analysis.get("ai_recommendations", [])[:3]  # Top 3
        await db.commit()
    
    return {
        "page_id": page_id,
        "optimizations_applied": list(optimizations.keys()),
        "details": optimizations,
        "new_optimization_score": page.ai_optimization_score if page else 0,
        "next_steps": [
            "Review applied optimizations",
            "Test with real users",
            "Monitor conversion metrics",
            "Consider A/B testing major changes"
        ]
    }


# Personalization

@router.post("/pages/{page_id}/personalization")
async def create_personalization_rules(
    page_id: str,
    rules: List[PersonalizationRule],
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Create dynamic personalization rules"""
    
    service = LandingPageService()
    
    # Convert to format expected by service
    target_segments = [
        {
            "name": rule.name,
            "description": rule.description or "",
            "rules": rule.targeting_rules,
            "priority": rule.priority
        }
        for rule in rules
    ]
    
    created_rules = await service.create_personalization_rules(
        page_id=page_id,
        target_segments=target_segments,
        db=db
    )
    
    return {
        "page_id": page_id,
        "rules_created": len(created_rules),
        "rules": [
            {
                "id": str(r.id),
                "name": r.name,
                "targeting": r.targeting_rules,
                "priority": r.priority
            }
            for r in created_rules
        ],
        "benefits": [
            "Increased relevance for each visitor",
            "Higher conversion rates",
            "Better user experience",
            "Automated content adaptation"
        ]
    }


@router.get("/pages/{page_id}/personalization")
async def get_personalization_performance(
    page_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get personalization performance metrics"""
    
    # Get dynamic content rules
    result = await db.execute(
        select(DynamicContent).where(
            and_(
                DynamicContent.page_id == page_id,
                DynamicContent.is_active == True
            )
        )
    )
    rules = result.scalars().all()
    
    return {
        "page_id": page_id,
        "active_rules": len(rules),
        "performance": [
            {
                "rule_id": str(r.id),
                "name": r.name,
                "times_shown": r.times_shown,
                "conversions": r.conversions,
                "conversion_rate": r.conversion_rate,
                "lift": ((r.conversion_rate - 2.35) / 2.35 * 100) if r.conversion_rate > 0 else 0  # vs baseline
            }
            for r in rules
        ],
        "overall_impact": {
            "personalized_visitors": sum(r.times_shown for r in rules),
            "additional_conversions": sum(r.conversions for r in rules),
            "avg_lift": sum((r.conversion_rate - 2.35) / 2.35 * 100 for r in rules if r.conversion_rate > 0) / len(rules) if rules else 0
        }
    }


# Publishing

@router.post("/pages/{page_id}/publish")
async def publish_landing_page(
    page_id: str,
    domain: Optional[str] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Publish landing page"""
    
    result = await db.execute(
        select(LandingPage).where(LandingPage.id == page_id)
    )
    page = result.scalar_one_or_none()
    
    if not page:
        raise HTTPException(status_code=404, detail="Page not found")
    
    # Update page
    page.status = PageStatus.PUBLISHED
    page.published_at = datetime.utcnow()
    
    if domain:
        page.domain = domain
        page.published_url = f"https://{domain}/{page.slug}"
    else:
        page.published_url = f"https://pages.hodos.ai/{page.slug}"
    
    await db.commit()
    
    return {
        "page_id": str(page.id),
        "status": page.status,
        "published_url": page.published_url,
        "ssl_enabled": page.ssl_enabled,
        "analytics": {
            "google_analytics": bool(page.analytics_integration),
            "facebook_pixel": bool(page.pixel_tracking),
            "conversion_tracking": True
        },
        "next_steps": [
            "Share your page URL",
            "Set up conversion tracking",
            "Monitor analytics",
            "Create A/B test variants"
        ]
    }


# Templates

@router.get("/templates")
async def get_page_templates(
    page_type: Optional[PageType] = None,
    category: Optional[str] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get available page templates"""
    
    query = select(PageTemplate)
    
    if page_type:
        query = query.where(PageTemplate.page_type == page_type.value)
    if category:
        query = query.where(PageTemplate.category == category)
    
    result = await db.execute(query.order_by(PageTemplate.avg_conversion_rate.desc()))
    templates = result.scalars().all()
    
    return {
        "templates": [
            {
                "id": str(t.id),
                "name": t.name,
                "category": t.category,
                "page_type": t.page_type,
                "thumbnail_url": t.thumbnail_url,
                "avg_conversion_rate": t.avg_conversion_rate,
                "mobile_optimized": t.mobile_optimized,
                "ai_enhanced": t.ai_enhanced,
                "industry_optimized": t.industry_optimized,
                "times_used": t.times_used,
                "performance_score": t.avg_performance_score
            }
            for t in templates
        ],
        "categories": list(set(t.category for t in templates if t.category)),
        "top_performers": [t.name for t in templates[:3]]
    }


# Analytics

@router.get("/analytics/benchmarks")
async def get_landing_page_benchmarks(
    industry: str = Query("general"),
    page_type: Optional[PageType] = None,
    current_user: User = Depends(get_current_active_user)
):
    """Get industry benchmarks for landing pages"""
    
    benchmarks = {
        "law_firm": {
            PageType.LEAD_CAPTURE: {
                "conversion_rate": 4.5,
                "bounce_rate": 45,
                "avg_time_on_page": 125,
                "form_completion": 68
            },
            PageType.APPOINTMENT: {
                "conversion_rate": 6.2,
                "bounce_rate": 38,
                "avg_time_on_page": 180,
                "form_completion": 75
            }
        },
        "general": {
            PageType.LEAD_CAPTURE: {
                "conversion_rate": 2.35,
                "bounce_rate": 55,
                "avg_time_on_page": 90,
                "form_completion": 50
            },
            PageType.SALES: {
                "conversion_rate": 1.95,
                "bounce_rate": 60,
                "avg_time_on_page": 120,
                "form_completion": 45
            }
        }
    }
    
    industry_data = benchmarks.get(industry, benchmarks["general"])
    
    if page_type:
        type_data = industry_data.get(page_type, industry_data.get(PageType.LEAD_CAPTURE))
        return {
            "industry": industry,
            "page_type": page_type.value,
            "benchmarks": type_data,
            "optimization_tips": [
                f"Aim for {type_data['conversion_rate']}%+ conversion rate",
                f"Keep bounce rate below {type_data['bounce_rate']}%",
                f"Optimize for {type_data['avg_time_on_page']}+ seconds on page",
                "Use progressive form fields for better completion"
            ]
        }
    
    return {
        "industry": industry,
        "benchmarks_by_type": industry_data,
        "insights": [
            "Law firms see 2x higher conversion rates",
            "Appointment pages convert better than general lead capture",
            "Mobile optimization can improve conversion by 30%+",
            "A/B testing headlines typically yields 10-20% improvement"
        ]
    }