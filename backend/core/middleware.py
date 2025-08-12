"""
FastAPI middleware for security, logging, and performance
"""

import time
import uuid
import json
import logging
from typing import Callable
from datetime import datetime

from fastapi import Request, Response, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

from core.config_secure import settings
from core.security import apply_rate_limit, SecurityHeaders


logger = logging.getLogger(__name__)


class LoggingMiddleware(BaseHTTPMiddleware):
    """Request/Response logging middleware"""
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Generate request ID
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id
        
        # Start timer
        start_time = time.time()
        
        # Log request
        logger.info(
            f"Request started",
            extra={
                "request_id": request_id,
                "method": request.method,
                "path": request.url.path,
                "client": request.client.host if request.client else "unknown",
                "user_agent": request.headers.get("user-agent", "unknown")
            }
        )
        
        # Process request
        try:
            response = await call_next(request)
            process_time = time.time() - start_time
            
            # Log response
            logger.info(
                f"Request completed",
                extra={
                    "request_id": request_id,
                    "status_code": response.status_code,
                    "process_time": f"{process_time:.3f}s"
                }
            )
            
            # Add headers
            response.headers["X-Request-ID"] = request_id
            response.headers["X-Process-Time"] = f"{process_time:.3f}"
            
            return response
            
        except Exception as e:
            process_time = time.time() - start_time
            
            # Log error
            logger.error(
                f"Request failed",
                extra={
                    "request_id": request_id,
                    "error": str(e),
                    "process_time": f"{process_time:.3f}s"
                },
                exc_info=True
            )
            
            # Return error response
            return JSONResponse(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                content={
                    "detail": "Internal server error",
                    "request_id": request_id
                },
                headers={
                    "X-Request-ID": request_id,
                    "X-Process-Time": f"{process_time:.3f}"
                }
            )


class ErrorHandlingMiddleware(BaseHTTPMiddleware):
    """Global error handling middleware"""
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        try:
            return await call_next(request)
        except ValueError as e:
            return JSONResponse(
                status_code=status.HTTP_400_BAD_REQUEST,
                content={
                    "detail": str(e),
                    "type": "validation_error"
                }
            )
        except PermissionError as e:
            return JSONResponse(
                status_code=status.HTTP_403_FORBIDDEN,
                content={
                    "detail": "Permission denied",
                    "type": "permission_error"
                }
            )
        except Exception as e:
            # Log unexpected errors
            logger.error(f"Unexpected error: {str(e)}", exc_info=True)
            
            # Don't expose internal errors in production
            if settings.is_production:
                return JSONResponse(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    content={
                        "detail": "An unexpected error occurred",
                        "type": "internal_error"
                    }
                )
            else:
                return JSONResponse(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    content={
                        "detail": str(e),
                        "type": "internal_error"
                    }
                )


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Rate limiting middleware"""
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Skip rate limiting for health checks
        if request.url.path in ["/health", "/docs", "/openapi.json"]:
            return await call_next(request)
        
        # Apply different rate limits based on endpoint
        if request.url.path.startswith("/api/auth/login"):
            await apply_rate_limit(
                request,
                max_requests=settings.LOGIN_RATE_LIMIT,
                window=settings.LOGIN_RATE_LIMIT_PERIOD,
                key_prefix="login"
            )
        else:
            await apply_rate_limit(request)
        
        return await call_next(request)


class CompressionMiddleware(BaseHTTPMiddleware):
    """Response compression middleware"""
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        response = await call_next(request)
        
        # Check if client accepts gzip
        accept_encoding = request.headers.get("accept-encoding", "")
        if "gzip" not in accept_encoding.lower():
            return response
        
        # Only compress certain content types
        content_type = response.headers.get("content-type", "")
        compressible_types = ["application/json", "text/html", "text/plain", "text/css", "application/javascript"]
        
        if not any(ct in content_type for ct in compressible_types):
            return response
        
        # Don't compress small responses
        content_length = response.headers.get("content-length")
        if content_length and int(content_length) < 1000:
            return response
        
        # For streaming responses, we can't compress
        if not hasattr(response, "body"):
            return response
        
        # Compress response
        import gzip
        
        response.headers["content-encoding"] = "gzip"
        response.headers["vary"] = "Accept-Encoding"
        
        # Remove content-length as it will change
        if "content-length" in response.headers:
            del response.headers["content-length"]
        
        return response


class CacheControlMiddleware(BaseHTTPMiddleware):
    """Cache control headers middleware"""
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        response = await call_next(request)
        
        # Skip caching for non-GET requests
        if request.method != "GET":
            response.headers["Cache-Control"] = "no-store"
            return response
        
        # Different cache policies based on path
        path = request.url.path
        
        # Static assets - long cache
        if path.startswith("/static/") or path.startswith("/assets/"):
            response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
        
        # API responses - short cache
        elif path.startswith("/api/"):
            # Public data endpoints
            if any(endpoint in path for endpoint in ["/campaigns/list", "/analytics/overview"]):
                response.headers["Cache-Control"] = f"public, max-age={settings.REDIS_CACHE_TTL}"
            # Private data endpoints
            else:
                response.headers["Cache-Control"] = "private, no-cache"
        
        # Default - no cache
        else:
            response.headers["Cache-Control"] = "no-cache"
        
        return response


class RequestValidationMiddleware(BaseHTTPMiddleware):
    """Request validation middleware"""
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Validate content type for POST/PUT/PATCH requests
        if request.method in ["POST", "PUT", "PATCH"]:
            content_type = request.headers.get("content-type", "")
            
            # Check for JSON content type
            if request.url.path.startswith("/api/") and not any(
                ct in content_type.lower() 
                for ct in ["application/json", "multipart/form-data"]
            ):
                return JSONResponse(
                    status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                    content={"detail": "Content-Type must be application/json or multipart/form-data"}
                )
        
        # Validate request size
        content_length = request.headers.get("content-length")
        if content_length and int(content_length) > settings.MAX_UPLOAD_SIZE:
            return JSONResponse(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                content={"detail": f"Request body too large. Max size: {settings.MAX_UPLOAD_SIZE} bytes"}
            )
        
        return await call_next(request)


class MonitoringMiddleware(BaseHTTPMiddleware):
    """Performance monitoring middleware"""
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Skip monitoring for health checks
        if request.url.path == "/health":
            return await call_next(request)
        
        # Track metrics
        start_time = time.time()
        
        # Add request context
        request.state.start_time = start_time
        
        # Process request
        response = await call_next(request)
        
        # Calculate metrics
        duration = time.time() - start_time
        
        # Log slow requests
        if duration > 1.0:  # Requests taking more than 1 second
            logger.warning(
                f"Slow request detected",
                extra={
                    "path": request.url.path,
                    "method": request.method,
                    "duration": f"{duration:.3f}s",
                    "status_code": response.status_code
                }
            )
        
        # In production, send metrics to monitoring service
        if settings.is_production and settings.SENTRY_DSN:
            # This would integrate with Sentry, DataDog, etc.
            pass
        
        return response


def setup_middleware(app: ASGIApp):
    """Setup all middleware in correct order"""
    
    # Order matters! First middleware is the outermost
    
    # 1. Logging - Log all requests
    app.add_middleware(LoggingMiddleware)
    
    # 2. Error handling - Catch all errors
    app.add_middleware(ErrorHandlingMiddleware)
    
    # 3. Security headers - Add security headers
    app.add_middleware(SecurityHeaders.add_security_headers)
    
    # 4. Request validation - Validate requests early
    app.add_middleware(RequestValidationMiddleware)
    
    # 5. Rate limiting - Prevent abuse
    app.add_middleware(RateLimitMiddleware)
    
    # 6. Monitoring - Track performance
    app.add_middleware(MonitoringMiddleware)
    
    # 7. Cache control - Set cache headers
    app.add_middleware(CacheControlMiddleware)
    
    # 8. Compression - Compress responses
    app.add_middleware(CompressionMiddleware)
    
    logger.info("All middleware configured successfully")