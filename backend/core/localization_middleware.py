"""
Localization Middleware
Handles automatic language detection and response localization
"""

from typing import Optional, Callable
from fastapi import Request, Response
from fastapi.responses import JSONResponse
import json

from services.localization_service import localization_service, Language
from loguru import logger


class LocalizationMiddleware:
    """Middleware for handling localization"""
    
    def __init__(self, app):
        self.app = app
    
    async def __call__(self, request: Request, call_next: Callable) -> Response:
        # Detect language from request
        language = await self._detect_request_language(request)
        
        # Store language in request state
        request.state.language = language
        
        # Process request
        response = await call_next(request)
        
        # Add language header to response
        response.headers["Content-Language"] = language.value
        
        # Handle error response localization
        if response.status_code >= 400:
            response = await self._localize_error_response(response, language)
        
        return response
    
    async def _detect_request_language(self, request: Request) -> Language:
        """Detect language from request"""
        
        # Priority order:
        # 1. Query parameter (?lang=es)
        # 2. User preference (if authenticated)
        # 3. Accept-Language header
        # 4. Default language
        
        # Check query parameter
        lang_param = request.query_params.get("lang")
        if lang_param:
            try:
                return Language(lang_param.lower())
            except ValueError:
                pass
        
        # Check user preference (would need to decode JWT token)
        # For now, skip this step
        
        # Check Accept-Language header
        accept_language = request.headers.get("accept-language")
        if accept_language:
            return localization_service.detect_language(
                accept_language_header=accept_language
            )
        
        return localization_service.default_language
    
    async def _localize_error_response(
        self, 
        response: Response, 
        language: Language
    ) -> Response:
        """Localize error responses"""
        
        # Only process JSON responses
        if response.headers.get("content-type", "").startswith("application/json"):
            try:
                # Read response body
                body = b""
                async for chunk in response.body_iterator:
                    body += chunk
                
                # Parse JSON
                data = json.loads(body.decode())
                
                # Localize error message if present
                if "detail" in data:
                    # Map common error messages to translation keys
                    error_key_map = {
                        "Not found": "error.not_found",
                        "Unauthorized": "error.unauthorized",
                        "Server error": "error.server_error",
                        "Validation error": "error.validation",
                        "Network error": "error.network"
                    }
                    
                    # Check if we have a translation key for this error
                    for error_text, key in error_key_map.items():
                        if error_text in data["detail"]:
                            data["detail"] = localization_service.translate(
                                key, language
                            )
                            break
                
                # Create new response with localized content
                return JSONResponse(
                    content=data,
                    status_code=response.status_code,
                    headers=dict(response.headers)
                )
            
            except Exception as e:
                logger.error(f"Error localizing response: {str(e)}")
        
        return response


def get_request_language(request: Request) -> Language:
    """Helper function to get language from request state"""
    return getattr(request.state, "language", localization_service.default_language)


def localize_response(data: dict, request: Request) -> dict:
    """Helper function to localize response data"""
    
    language = get_request_language(request)
    
    # Define keys that should be translated
    translatable_keys = ["message", "title", "description", "label", "placeholder"]
    
    def _localize_dict(obj: dict) -> dict:
        """Recursively localize dictionary values"""
        localized = {}
        
        for key, value in obj.items():
            if key in translatable_keys and isinstance(value, str):
                # Check if value looks like a translation key
                if "." in value and not value.startswith("http"):
                    localized[key] = localization_service.translate(value, language)
                else:
                    localized[key] = value
            elif isinstance(value, dict):
                localized[key] = _localize_dict(value)
            elif isinstance(value, list):
                localized[key] = [
                    _localize_dict(item) if isinstance(item, dict) else item
                    for item in value
                ]
            else:
                localized[key] = value
        
        return localized
    
    return _localize_dict(data)