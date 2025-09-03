"""International Expansion API Endpoints.

REST API endpoints for managing international market expansion,
compliance, localization, and global operations.
"""

import asyncio
import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, validator

from ..core.international_expansion_orchestrator import (
    InternationalExpansionOrchestrator,
    MarketRegion,
    ExpansionStatus,
    ExpansionPlan,
    MarketConfig
)
from ..services.multi_jurisdiction_compliance_service import (
    MultiJurisdictionComplianceService,
    ComplianceArea,
    ComplianceStatus
)
from ..services.internationalization_localization_service import (
    InternationalizationLocalizationService,
    SupportedLanguage,
    SupportedCurrency,
    LocalizationContext
)
from ..core.security_middleware import verify_api_key
from ..core.metrics import MetricsCollector

logger = logging.getLogger(__name__)

# Initialize services
expansion_orchestrator = InternationalExpansionOrchestrator()
compliance_service = MultiJurisdictionComplianceService()
localization_service = InternationalizationLocalizationService()
metrics = MetricsCollector()

# Create API router
router = APIRouter(
    prefix="/api/v1/international",
    tags=["international_expansion"],
    dependencies=[Depends(verify_api_key)]
)


# Pydantic models for request/response
class ExpansionPlanRequest(BaseModel):
    """Request model for creating expansion plan."""
    
    region: str = Field(..., description="Target market region")
    custom_config: Optional[Dict[str, Any]] = Field(None, description="Custom configuration overrides")
    priority: str = Field("medium", description="Expansion priority level")
    budget_limit: Optional[float] = Field(None, description="Budget limit for expansion")
    timeline_months: Optional[int] = Field(12, description="Target timeline in months")

    @validator('region')
    def validate_region(cls, v):
        """Validate region is supported."""
        try:
            MarketRegion(v.lower())
        except ValueError:
            raise ValueError(f"Unsupported region: {v}")
        return v.lower()


class ExpansionPlanResponse(BaseModel):
    """Response model for expansion plan."""
    
    region: str
    status: str
    timeline: Dict[str, str]
    budget_total: float
    milestones_count: int
    risk_level: str
    success_metrics: Dict[str, Any]
    created_date: str


class ComplianceAssessmentRequest(BaseModel):
    """Request model for compliance assessment."""
    
    jurisdiction: str = Field(..., description="Jurisdiction code (e.g., 'CA', 'GB', 'EU', 'AU')")
    requirement_id: Optional[str] = Field(None, description="Specific requirement ID to assess")
    assessor: str = Field("api_user", description="Name of person/system performing assessment")
    force_refresh: bool = Field(False, description="Force refresh of cached assessments")


class TranslationRequest(BaseModel):
    """Request model for content translation."""
    
    content: str = Field(..., description="Content to translate")
    source_language: str = Field("en", description="Source language code")
    target_language: str = Field(..., description="Target language code")
    context: str = Field("marketing_content", description="Context for translation")
    legal_review: bool = Field(True, description="Require legal review")
    cultural_adaptation: bool = Field(True, description="Apply cultural adaptations")

    @validator('source_language', 'target_language')
    def validate_languages(cls, v):
        """Validate language codes."""
        try:
            SupportedLanguage(v)
        except ValueError:
            raise ValueError(f"Unsupported language: {v}")
        return v


class MarketMetricsUpdate(BaseModel):
    """Request model for updating market metrics."""
    
    customer_count: Optional[int] = Field(None, description="Current customer count")
    revenue: Optional[float] = Field(None, description="Current revenue")
    compliance_status: Optional[str] = Field(None, description="Compliance status update")
    completed_milestones: Optional[List[str]] = Field(None, description="Completed milestones")


# Expansion Management Endpoints
@router.post("/expansion/plan", response_model=ExpansionPlanResponse)
async def create_expansion_plan(request: ExpansionPlanRequest):
    """Create a comprehensive expansion plan for a target market."""
    
    try:
        region = MarketRegion(request.region)
        
        # Create expansion plan
        plan = await expansion_orchestrator.create_expansion_plan(
            region=region,
            custom_config=request.custom_config
        )
        
        # Track API usage
        await metrics.track_event("expansion_plan_created_api", {
            "region": region.value,
            "budget": sum(plan.budget_allocation.values()),
            "timeline_months": request.timeline_months or 12
        })
        
        return ExpansionPlanResponse(
            region=region.value,
            status=plan.status.value,
            timeline={k: v.isoformat() for k, v in plan.timeline.items()},
            budget_total=sum(plan.budget_allocation.values()),
            milestones_count=len(plan.milestones),
            risk_level=plan.risk_assessment.get("overall_risk_level", "medium"),
            success_metrics=plan.success_metrics,
            created_date=datetime.now(timezone.utc).isoformat()
        )
        
    except Exception as e:
        logger.error(f"Error creating expansion plan: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create expansion plan: {str(e)}"
        )


@router.post("/expansion/execute/{region}")
async def execute_expansion(region: str):
    """Execute expansion plan for a specific region."""
    
    try:
        market_region = MarketRegion(region.lower())
        
        result = await expansion_orchestrator.execute_expansion(market_region)
        
        await metrics.track_event("expansion_executed_api", {
            "region": region,
            "execution_started": True
        })
        
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={
                "success": True,
                "message": f"Expansion execution started for {region}",
                "result": result
            }
        )
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error executing expansion: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to execute expansion: {str(e)}"
        )


@router.get("/expansion/status")
async def get_expansion_status(region: Optional[str] = Query(None, description="Specific region to check")):
    """Get current expansion status for all regions or specific region."""
    
    try:
        if region:
            market_region = MarketRegion(region.lower())
            status_data = await expansion_orchestrator.get_expansion_status(market_region)
        else:
            status_data = await expansion_orchestrator.get_expansion_status()
        
        await metrics.track_event("expansion_status_checked_api", {
            "region": region or "all",
            "status_count": len(status_data) if isinstance(status_data, dict) else 1
        })
        
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={
                "success": True,
                "status": status_data,
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
        )
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error getting expansion status: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get expansion status: {str(e)}"
        )


@router.put("/expansion/metrics/{region}")
async def update_market_metrics(region: str, metrics_update: MarketMetricsUpdate):
    """Update market performance metrics for a specific region."""
    
    try:
        market_region = MarketRegion(region.lower())
        
        # Convert Pydantic model to dict, excluding None values
        update_data = {k: v for k, v in metrics_update.dict().items() if v is not None}
        
        await expansion_orchestrator.update_market_metrics(market_region, update_data)
        
        await metrics.track_event("market_metrics_updated_api", {
            "region": region,
            "metrics_updated": list(update_data.keys())
        })
        
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={
                "success": True,
                "message": f"Market metrics updated for {region}",
                "updated_fields": list(update_data.keys())
            }
        )
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error updating market metrics: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update market metrics: {str(e)}"
        )


@router.get("/expansion/summary")
async def get_global_expansion_summary():
    """Get comprehensive summary of all international expansion activities."""
    
    try:
        summary = await expansion_orchestrator.get_global_expansion_summary()
        
        await metrics.track_event("global_summary_requested_api", {
            "total_markets": summary["overview"]["total_markets_configured"],
            "active_expansions": summary["overview"]["active_expansions"]
        })
        
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={
                "success": True,
                "summary": summary,
                "generated_at": datetime.now(timezone.utc).isoformat()
            }
        )
        
    except Exception as e:
        logger.error(f"Error getting global summary: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get global expansion summary: {str(e)}"
        )


@router.get("/expansion/report/{region}")
async def generate_expansion_report(region: str, report_type: str = Query("comprehensive", description="Type of report to generate")):
    """Generate detailed expansion report for a specific region."""
    
    try:
        market_region = MarketRegion(region.lower())
        
        report = await expansion_orchestrator.generate_expansion_report(market_region)
        
        await metrics.track_event("expansion_report_generated_api", {
            "region": region,
            "report_type": report_type
        })
        
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={
                "success": True,
                "report": report,
                "generated_at": datetime.now(timezone.utc).isoformat()
            }
        )
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error generating expansion report: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate expansion report: {str(e)}"
        )


# Compliance Management Endpoints
@router.post("/compliance/assess")
async def assess_compliance(request: ComplianceAssessmentRequest):
    """Perform compliance assessment for a specific jurisdiction."""
    
    try:
        # Load requirements if not already loaded
        requirements = await compliance_service.load_requirements_for_jurisdiction(request.jurisdiction)
        
        if request.requirement_id:
            # Assess specific requirement
            assessment = await compliance_service.assess_compliance(
                jurisdiction=request.jurisdiction,
                requirement_id=request.requirement_id,
                assessor=request.assessor
            )
            
            result = {
                "assessment": {
                    "requirement_id": assessment.requirement_id,
                    "jurisdiction": assessment.jurisdiction,
                    "status": assessment.status.value,
                    "compliance_score": assessment.compliance_score,
                    "risk_score": assessment.risk_score,
                    "findings": assessment.findings,
                    "recommendations": assessment.recommendations,
                    "assessment_date": assessment.assessment_date.isoformat(),
                    "next_review_date": assessment.next_review_date.isoformat()
                }
            }
        else:
            # Load all requirements for jurisdiction
            result = {
                "requirements_loaded": len(requirements),
                "jurisdiction": request.jurisdiction,
                "requirements": [
                    {
                        "id": req.id,
                        "area": req.area.value,
                        "title": req.title,
                        "mandatory": req.mandatory,
                        "penalty_risk_level": req.penalty_risk_level,
                        "implementation_complexity": req.implementation_complexity
                    }
                    for req in requirements
                ]
            }
        
        await metrics.track_event("compliance_assessment_api", {
            "jurisdiction": request.jurisdiction,
            "requirement_id": request.requirement_id,
            "assessor": request.assessor
        })
        
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={
                "success": True,
                "result": result,
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
        )
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error in compliance assessment: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to perform compliance assessment: {str(e)}"
        )


@router.get("/compliance/dashboard/{jurisdiction}")
async def get_compliance_dashboard(jurisdiction: str):
    """Get comprehensive compliance dashboard for a jurisdiction."""
    
    try:
        dashboard = await compliance_service.get_jurisdiction_compliance_dashboard(jurisdiction)
        
        await metrics.track_event("compliance_dashboard_requested_api", {
            "jurisdiction": jurisdiction,
            "total_requirements": dashboard["overall_metrics"]["total_requirements"]
        })
        
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={
                "success": True,
                "dashboard": dashboard,
                "generated_at": datetime.now(timezone.utc).isoformat()
            }
        )
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error getting compliance dashboard: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get compliance dashboard: {str(e)}"
        )


@router.get("/compliance/report/{jurisdiction}")
async def generate_compliance_report(jurisdiction: str, report_type: str = Query("comprehensive", description="Type of report")):
    """Generate detailed compliance report for a jurisdiction."""
    
    try:
        report = await compliance_service.generate_compliance_report(
            jurisdiction=jurisdiction,
            report_type=report_type
        )
        
        await metrics.track_event("compliance_report_generated_api", {
            "jurisdiction": jurisdiction,
            "report_type": report_type
        })
        
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={
                "success": True,
                "report": report,
                "generated_at": datetime.now(timezone.utc).isoformat()
            }
        )
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error generating compliance report: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate compliance report: {str(e)}"
        )


# Localization Management Endpoints
@router.post("/localization/translate")
async def translate_content(request: TranslationRequest):
    """Translate content with legal and cultural adaptation."""
    
    try:
        source_lang = SupportedLanguage(request.source_language)
        target_lang = SupportedLanguage(request.target_language)
        context = LocalizationContext(request.context)
        
        result = await localization_service.translate_content(
            content=request.content,
            source_language=source_lang,
            target_language=target_lang,
            context=context,
            legal_review=request.legal_review
        )
        
        await metrics.track_event("content_translated_api", {
            "source_language": source_lang.value,
            "target_language": target_lang.value,
            "context": context.value,
            "content_length": len(request.content),
            "quality_rating": result.quality_rating
        })
        
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={
                "success": True,
                "translation": {
                    "request_id": result.request_id,
                    "translated_text": result.translated_text,
                    "confidence_score": result.confidence_score,
                    "quality_rating": result.quality_rating,
                    "cultural_adaptations": result.cultural_adaptations,
                    "legal_compliance_notes": result.legal_compliance_notes,
                    "glossary_terms_used": result.glossary_terms_used,
                    "alternative_translations": result.alternative_translations
                },
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
        )
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error in content translation: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to translate content: {str(e)}"
        )


@router.get("/localization/config/{locale_code}")
async def get_locale_configuration(locale_code: str):
    """Get configuration for a specific locale."""
    
    try:
        config = await localization_service.get_locale_configuration(locale_code)
        
        await metrics.track_event("locale_config_requested_api", {
            "locale_code": locale_code
        })
        
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={
                "success": True,
                "configuration": {
                    "locale_code": config.locale_code,
                    "language": config.language.value,
                    "country_code": config.country_code,
                    "currency": config.currency.value,
                    "date_format": config.date_format,
                    "time_format": config.time_format,
                    "number_format": config.number_format,
                    "cultural_preferences": config.cultural_preferences,
                    "legal_requirements": config.legal_requirements,
                    "market_specific_terms": config.market_specific_terms
                }
            }
        )
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error getting locale configuration: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get locale configuration: {str(e)}"
        )


@router.get("/localization/cultural-guidelines/{locale_code}")
async def get_cultural_guidelines(locale_code: str):
    """Get cultural guidelines for a specific locale."""
    
    try:
        guidelines = await localization_service.get_cultural_guidelines(locale_code)
        
        await metrics.track_event("cultural_guidelines_requested_api", {
            "locale_code": locale_code
        })
        
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={
                "success": True,
                "guidelines": guidelines
            }
        )
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error getting cultural guidelines: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get cultural guidelines: {str(e)}"
        )


@router.post("/localization/format/currency")
async def format_currency(
    amount: float = Query(..., description="Amount to format"),
    currency: str = Query(..., description="Currency code"),
    locale_code: str = Query(..., description="Locale for formatting")
):
    """Format currency for specific locale."""
    
    try:
        currency_enum = SupportedCurrency(currency.upper())
        formatted = await localization_service.format_currency(amount, currency_enum, locale_code)
        
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={
                "success": True,
                "formatted_currency": formatted,
                "amount": amount,
                "currency": currency.upper(),
                "locale": locale_code
            }
        )
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error formatting currency: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to format currency: {str(e)}"
        )


@router.post("/localization/format/date")
async def format_date(
    date_string: str = Query(..., description="Date in ISO format"),
    locale_code: str = Query(..., description="Locale for formatting"),
    format_type: str = Query("medium", description="Format type (short, medium, long, legal)")
):
    """Format date for specific locale."""
    
    try:
        date_obj = datetime.fromisoformat(date_string.replace('Z', '+00:00'))
        formatted = await localization_service.format_date(date_obj, locale_code, format_type)
        
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={
                "success": True,
                "formatted_date": formatted,
                "original_date": date_string,
                "locale": locale_code,
                "format_type": format_type
            }
        )
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error formatting date: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to format date: {str(e)}"
        )


@router.get("/localization/validate/{locale_code}")
async def validate_localization(locale_code: str):
    """Validate completeness of localization for a locale."""
    
    try:
        validation = await localization_service.validate_localization_completeness(locale_code)
        
        await metrics.track_event("localization_validated_api", {
            "locale_code": locale_code,
            "completeness_score": validation["overall_completeness"]
        })
        
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={
                "success": True,
                "validation": validation
            }
        )
        
    except Exception as e:
        logger.error(f"Error validating localization: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to validate localization: {str(e)}"
        )


@router.get("/localization/export/{locale_code}")
async def export_localization_package(locale_code: str):
    """Export complete localization package for a locale."""
    
    try:
        package = await localization_service.export_localization_package(locale_code)
        
        await metrics.track_event("localization_package_exported_api", {
            "locale_code": locale_code
        })
        
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={
                "success": True,
                "package": package
            }
        )
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error exporting localization package: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to export localization package: {str(e)}"
        )


# Health and Status Endpoints
@router.get("/health")
async def health_check():
    """Health check endpoint for international expansion services."""
    
    try:
        # Test core services
        expansion_health = len(expansion_orchestrator.market_configs) > 0
        compliance_health = len(compliance_service.jurisdiction_profiles) > 0
        localization_health = len(localization_service.locale_configurations) > 0
        
        overall_health = expansion_health and compliance_health and localization_health
        
        return JSONResponse(
            status_code=status.HTTP_200_OK if overall_health else status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "status": "healthy" if overall_health else "degraded",
                "services": {
                    "expansion_orchestrator": "healthy" if expansion_health else "unhealthy",
                    "compliance_service": "healthy" if compliance_health else "unhealthy",
                    "localization_service": "healthy" if localization_health else "unhealthy"
                },
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "version": "1.0.0"
            }
        )
        
    except Exception as e:
        logger.error(f"Health check error: {e}")
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "status": "unhealthy",
                "error": str(e),
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
        )


@router.get("/supported-markets")
async def get_supported_markets():
    """Get list of all supported markets and their capabilities."""
    
    try:
        markets = []
        
        for region in MarketRegion:
            market_info = {
                "region": region.value,
                "name": region.name,
                "expansion_configured": region in expansion_orchestrator.market_configs,
                "compliance_supported": region.value.upper() in compliance_service.jurisdiction_profiles,
                "localization_available": any(
                    config.country_code == region.value.upper() 
                    for config in localization_service.locale_configurations.values()
                )
            }
            markets.append(market_info)
        
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={
                "success": True,
                "supported_markets": markets,
                "total_markets": len(markets),
                "fully_configured": len([m for m in markets if all([m["expansion_configured"], m["compliance_supported"], m["localization_available"]])])
            }
        )
        
    except Exception as e:
        logger.error(f"Error getting supported markets: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get supported markets: {str(e)}"
        )