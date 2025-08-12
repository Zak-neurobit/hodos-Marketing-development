"""
Localization API endpoints
Multi-language support and internationalization
"""

from typing import Dict, Any, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Header, Response
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger
import io

from core.database import get_db
from core.auth import get_current_user
from core.rate_limiter import rate_limit
from models import User
from services.localization_service import (
    localization_service,
    Language
)


router = APIRouter(prefix="/api/v1/localization")


@router.get("/languages")
@rate_limit(tier="standard")
async def get_supported_languages() -> Dict[str, Any]:
    """
    Get list of supported languages
    Returns all available languages with metadata
    """
    
    languages = localization_service.get_supported_languages()
    
    return {
        "status": "success",
        "data": {
            "languages": languages,
            "total": len(languages),
            "default_language": localization_service.default_language.value
        }
    }


@router.get("/translate/{key}")
@rate_limit(tier="standard")
async def translate_key(
    key: str,
    language: Optional[str] = Query(None, description="Target language code"),
    accept_language: Optional[str] = Header(None),
    current_user: Optional[User] = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Translate a single key
    Returns translation for the specified key in the target language
    """
    
    # Determine language
    if not language:
        # Check user preference
        if current_user and hasattr(current_user, 'language_preference'):
            language = current_user.language_preference
        else:
            # Use Accept-Language header
            language = localization_service.detect_language(
                accept_language_header=accept_language
            ).value
    
    try:
        translation = localization_service.translate(key, language)
        
        return {
            "status": "success",
            "data": {
                "key": key,
                "language": language,
                "translation": translation
            }
        }
    
    except Exception as e:
        logger.error(f"Translation error: {str(e)}")
        raise HTTPException(status_code=500, detail="Translation failed")


@router.post("/translate/bulk")
@rate_limit(tier="standard")
async def translate_bulk(
    keys: List[str],
    language: Optional[str] = Query(None, description="Target language code"),
    accept_language: Optional[str] = Header(None),
    current_user: Optional[User] = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Translate multiple keys at once
    Efficient bulk translation for UI components
    """
    
    # Determine language
    if not language:
        if current_user and hasattr(current_user, 'language_preference'):
            language = current_user.language_preference
        else:
            language = localization_service.detect_language(
                accept_language_header=accept_language
            ).value
    
    try:
        translations = localization_service.translate_bulk(keys, language)
        
        return {
            "status": "success",
            "data": {
                "language": language,
                "translations": translations,
                "count": len(translations)
            }
        }
    
    except Exception as e:
        logger.error(f"Bulk translation error: {str(e)}")
        raise HTTPException(status_code=500, detail="Bulk translation failed")


@router.get("/locale/{language}")
@rate_limit(tier="standard")
async def get_locale_data(
    language: str
) -> Dict[str, Any]:
    """
    Get locale-specific formatting data
    Returns date formats, currency symbols, and other locale data
    """
    
    try:
        locale_data = localization_service.get_locale_data(language)
        
        return {
            "status": "success",
            "data": {
                "language": language,
                "locale": locale_data
            }
        }
    
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid language code")


@router.post("/format/number")
@rate_limit(tier="standard")
async def format_number(
    number: float,
    language: str,
    decimal_places: int = 2
) -> Dict[str, Any]:
    """
    Format number according to locale
    Handles thousand separators and decimal formatting
    """
    
    try:
        formatted = localization_service.format_number(
            number, language, decimal_places
        )
        
        return {
            "status": "success",
            "data": {
                "original": number,
                "formatted": formatted,
                "language": language
            }
        }
    
    except Exception as e:
        logger.error(f"Number formatting error: {str(e)}")
        raise HTTPException(status_code=500, detail="Number formatting failed")


@router.post("/format/currency")
@rate_limit(tier="standard")
async def format_currency(
    amount: float,
    language: str,
    currency: Optional[str] = None
) -> Dict[str, Any]:
    """
    Format currency according to locale
    Handles currency symbols and formatting conventions
    """
    
    try:
        formatted = localization_service.format_currency(
            amount, language, currency
        )
        
        return {
            "status": "success",
            "data": {
                "original": amount,
                "formatted": formatted,
                "language": language,
                "currency": currency
            }
        }
    
    except Exception as e:
        logger.error(f"Currency formatting error: {str(e)}")
        raise HTTPException(status_code=500, detail="Currency formatting failed")


@router.post("/format/date")
@rate_limit(tier="standard")
async def format_date(
    date: str,
    language: str,
    include_time: bool = False
) -> Dict[str, Any]:
    """
    Format date according to locale
    Handles date and time formatting conventions
    """
    
    from datetime import datetime
    
    try:
        # Parse date string
        dt = datetime.fromisoformat(date.replace('Z', '+00:00'))
        
        formatted = localization_service.format_date(
            dt, language, include_time
        )
        
        return {
            "status": "success",
            "data": {
                "original": date,
                "formatted": formatted,
                "language": language,
                "include_time": include_time
            }
        }
    
    except Exception as e:
        logger.error(f"Date formatting error: {str(e)}")
        raise HTTPException(status_code=400, detail="Invalid date format")


@router.get("/coverage/{language}")
@rate_limit(tier="standard")
async def get_translation_coverage(
    language: str,
    current_user: User = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Get translation coverage statistics
    Shows completion percentage and missing translations
    """
    
    coverage = await localization_service.get_translation_coverage(language)
    
    if "error" in coverage:
        raise HTTPException(status_code=400, detail=coverage["error"])
    
    return {
        "status": "success",
        "data": coverage
    }


@router.get("/export/{language}")
@rate_limit(tier="standard")
async def export_translations(
    language: str,
    format: str = Query("json", regex="^(json|po)$"),
    current_user: User = Depends(get_current_user)
) -> StreamingResponse:
    """
    Export translations for a language
    Download translations in JSON or PO format
    """
    
    try:
        content = localization_service.export_translations(language, format)
        
        # Set appropriate content type and filename
        if format == "json":
            media_type = "application/json"
            filename = f"translations_{language}.json"
        else:  # po
            media_type = "text/x-po"
            filename = f"translations_{language}.po"
        
        return StreamingResponse(
            io.BytesIO(content.encode('utf-8')),
            media_type=media_type,
            headers={
                "Content-Disposition": f"attachment; filename={filename}"
            }
        )
    
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Export error: {str(e)}")
        raise HTTPException(status_code=500, detail="Export failed")


@router.post("/import/{language}")
@rate_limit(tier="premium")
async def import_translations(
    language: str,
    content: str,
    format: str = Query("json", regex="^(json|po)$"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Import translations for a language
    Upload translations in JSON or PO format
    """
    
    from core.audit_logger import audit_logger
    
    try:
        result = localization_service.import_translations(
            language, content, format
        )
        
        # Log audit event
        await audit_logger.log_event(
            event_type="TRANSLATIONS_IMPORTED",
            user_id=str(current_user.id),
            resource_type="localization",
            resource_id=language,
            details={
                "format": format,
                "imported_count": result["imported_count"],
                "errors": len(result["errors"])
            },
            db=db
        )
        
        return {
            "status": "success",
            "data": result
        }
    
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Import error: {str(e)}")
        raise HTTPException(status_code=500, detail="Import failed")


@router.put("/user/language")
@rate_limit(tier="standard")
async def update_user_language(
    language: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Update user's language preference
    Set preferred language for authenticated user
    """
    
    # Validate language
    try:
        lang_enum = Language(language.lower())
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid language code")
    
    # Update user preference
    current_user.language_preference = lang_enum.value
    await db.commit()
    
    return {
        "status": "success",
        "message": "Language preference updated",
        "data": {
            "language": lang_enum.value,
            "name": next(
                (l["name"] for l in localization_service.get_supported_languages() 
                 if l["code"] == lang_enum.value),
                lang_enum.value
            )
        }
    }


@router.post("/detect")
@rate_limit(tier="standard")
async def detect_language(
    accept_language: Optional[str] = Header(None),
    user_preference: Optional[str] = None
) -> Dict[str, Any]:
    """
    Detect user's preferred language
    Based on user preference or browser settings
    """
    
    detected_language = localization_service.detect_language(
        accept_language_header=accept_language,
        user_preference=user_preference
    )
    
    return {
        "status": "success",
        "data": {
            "detected_language": detected_language.value,
            "source": "user_preference" if user_preference else "browser"
        }
    }


@router.get("/ui-bundle/{language}")
@rate_limit(tier="standard")
async def get_ui_translations(
    language: str,
    section: Optional[str] = Query(None, description="UI section to load")
) -> Dict[str, Any]:
    """
    Get UI translation bundle
    Optimized endpoint for loading all UI translations at once
    """
    
    try:
        # Define UI sections
        ui_sections = {
            "common": [
                "common.welcome", "common.dashboard", "common.settings",
                "common.logout", "common.save", "common.cancel", "common.delete",
                "common.edit", "common.create", "common.search", "common.filter",
                "common.export", "common.import", "common.loading", "common.error",
                "common.success", "common.warning", "common.info"
            ],
            "auth": [
                "auth.login", "auth.signup", "auth.email", "auth.password",
                "auth.forgot_password", "auth.reset_password", "auth.two_factor"
            ],
            "campaign": [
                "campaign.title", "campaign.create", "campaign.name", "campaign.status",
                "campaign.budget", "campaign.performance", "campaign.impressions",
                "campaign.clicks", "campaign.conversions", "campaign.ctr",
                "campaign.cpc", "campaign.roas"
            ],
            "analytics": [
                "analytics.overview", "analytics.metrics", "analytics.reports",
                "analytics.insights", "analytics.export_data"
            ],
            "ai": [
                "ai.content_generation", "ai.optimization", "ai.predictions",
                "ai.recommendations"
            ],
            "error": [
                "error.not_found", "error.unauthorized", "error.server_error",
                "error.validation", "error.network"
            ]
        }
        
        # Get requested sections or all
        if section and section in ui_sections:
            keys = ui_sections[section]
        else:
            keys = []
            for section_keys in ui_sections.values():
                keys.extend(section_keys)
        
        translations = localization_service.translate_bulk(keys, language)
        locale_data = localization_service.get_locale_data(language)
        
        return {
            "status": "success",
            "data": {
                "language": language,
                "translations": translations,
                "locale": locale_data,
                "sections": list(ui_sections.keys()) if not section else [section]
            }
        }
    
    except Exception as e:
        logger.error(f"UI bundle error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to load UI translations")


@router.post("/add-translation")
@rate_limit(tier="premium")
async def add_custom_translation(
    key: str,
    translations: Dict[str, str],
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Add or update a custom translation
    Allows dynamic addition of translations
    """
    
    from core.audit_logger import audit_logger
    
    # Validate languages
    invalid_languages = []
    for lang in translations.keys():
        try:
            Language(lang.lower())
        except ValueError:
            invalid_languages.append(lang)
    
    if invalid_languages:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid language codes: {', '.join(invalid_languages)}"
        )
    
    # Add translation
    success = await localization_service.add_translation(key, translations)
    
    if success:
        # Log audit event
        await audit_logger.log_event(
            event_type="TRANSLATION_ADDED",
            user_id=str(current_user.id),
            resource_type="translation",
            resource_id=key,
            details={
                "languages": list(translations.keys())
            },
            db=db
        )
        
        return {
            "status": "success",
            "message": "Translation added successfully",
            "data": {
                "key": key,
                "languages": list(translations.keys())
            }
        }
    else:
        raise HTTPException(status_code=500, detail="Failed to add translation")


@router.get("/missing-translations")
@rate_limit(tier="standard")
async def get_missing_translations(
    language: Optional[str] = None,
    current_user: User = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Get missing translations report
    Shows which keys need translation for each language
    """
    
    missing_report = {}
    
    if language:
        # Get coverage for specific language
        coverage = await localization_service.get_translation_coverage(language)
        if "error" not in coverage:
            missing_report[language] = {
                "missing_count": coverage["missing_keys"],
                "coverage_percentage": coverage["coverage_percentage"],
                "sample_keys": coverage["missing_keys_sample"]
            }
    else:
        # Get coverage for all non-English languages
        for lang in localization_service.supported_languages:
            if lang != Language.EN:  # Skip English as it's the base
                coverage = await localization_service.get_translation_coverage(lang)
                if "error" not in coverage and coverage["missing_keys"] > 0:
                    missing_report[lang.value] = {
                        "missing_count": coverage["missing_keys"],
                        "coverage_percentage": coverage["coverage_percentage"],
                        "sample_keys": coverage["missing_keys_sample"][:5]  # Limit sample
                    }
    
    # Sort by coverage percentage
    sorted_report = dict(
        sorted(
            missing_report.items(),
            key=lambda x: x[1]["coverage_percentage"]
        )
    )
    
    return {
        "status": "success",
        "data": {
            "languages_needing_translation": len(sorted_report),
            "report": sorted_report
        }
    }