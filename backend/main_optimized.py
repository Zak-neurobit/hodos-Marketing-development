"""
HODOS Marketing Platform - Optimized Main Application
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from core.config_secure import settings
from core.database_optimized import db_manager
from core.middleware import setup_middleware
from core.security import rate_limiter

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format=settings.LOG_FORMAT
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events"""
    logger.info(f"Starting {settings.APP_NAME} v{settings.VERSION}")
    logger.info(f"Environment: {settings.ENVIRONMENT}")
    
    # Initialize database
    await db_manager.initialize()
    
    # Initialize rate limiter
    await rate_limiter.init()
    
    # Create tables if in development
    if settings.is_development:
        await db_manager.create_tables()
    
    # Health check
    db_health = await db_manager.health_check()
    if not db_health:
        logger.error("Database health check failed!")
    else:
        logger.info("Database connection established")
    
    # Log available endpoints
    logger.info(f"API ready with {len(app.routes)} endpoints")
    
    yield
    
    # Cleanup
    logger.info("Shutting down application...")
    await db_manager.close()
    if rate_limiter.redis:
        await rate_limiter.redis.close()


# Create FastAPI app
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.VERSION,
    description="AI-powered marketing automation and optimization platform",
    docs_url="/docs" if settings.is_development else None,  # Disable docs in production
    redoc_url="/redoc" if settings.is_development else None,
    openapi_url="/openapi.json" if settings.is_development else None,
    lifespan=lifespan
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS if settings.CORS_ORIGINS else ["http://localhost:3000"],
    allow_credentials=settings.CORS_ALLOW_CREDENTIALS,
    allow_methods=settings.CORS_ALLOW_METHODS,
    allow_headers=settings.CORS_ALLOW_HEADERS,
)

# Setup all middleware
setup_middleware(app)

# Import and register routers
from api import (
    auth, campaigns, workspaces, analytics,
    billing, integrations, seo, messaging
)

# API v1 routes
app.include_router(auth.router, prefix="/api/v1/auth", tags=["Authentication"])
app.include_router(campaigns.router, prefix="/api/v1/campaigns", tags=["Campaigns"])
app.include_router(workspaces.router, prefix="/api/v1/workspaces", tags=["Workspaces"])
app.include_router(analytics.router, prefix="/api/v1/analytics", tags=["Analytics"])
app.include_router(billing.router, prefix="/api/v1/billing", tags=["Billing"])
app.include_router(integrations.router, prefix="/api/v1/integrations", tags=["Integrations"])
app.include_router(seo.router, prefix="/api/v1/seo", tags=["SEO"])
app.include_router(messaging.router, prefix="/api/v1/messaging", tags=["Messaging"])

# Root endpoint
@app.get("/")
async def root():
    """Root endpoint with API information"""
    return {
        "name": settings.APP_NAME,
        "version": settings.VERSION,
        "environment": settings.ENVIRONMENT,
        "docs": "/docs" if settings.is_development else "Disabled in production",
        "health": "/health"
    }

# Health check endpoint
@app.get("/health")
async def health_check():
    """Comprehensive health check"""
    
    # Check database
    db_healthy = await db_manager.health_check()
    db_pool = await db_manager.get_pool_status()
    
    # Check Redis
    redis_healthy = True
    try:
        if rate_limiter.redis:
            await rate_limiter.redis.ping()
    except:
        redis_healthy = False
    
    # Overall health
    healthy = db_healthy and redis_healthy
    
    return JSONResponse(
        status_code=200 if healthy else 503,
        content={
            "status": "healthy" if healthy else "unhealthy",
            "version": settings.VERSION,
            "environment": settings.ENVIRONMENT,
            "services": {
                "database": {
                    "healthy": db_healthy,
                    "pool": db_pool
                },
                "redis": {
                    "healthy": redis_healthy
                }
            }
        }
    )

# API information endpoint
@app.get("/api/v1")
async def api_info():
    """API version information"""
    return {
        "version": "1.0",
        "endpoints": {
            "auth": "/api/v1/auth",
            "campaigns": "/api/v1/campaigns",
            "workspaces": "/api/v1/workspaces",
            "analytics": "/api/v1/analytics",
            "billing": "/api/v1/billing",
            "integrations": "/api/v1/integrations",
            "seo": "/api/v1/seo",
            "messaging": "/api/v1/messaging"
        }
    }

# Custom error handlers
@app.exception_handler(404)
async def not_found_handler(request: Request, exc):
    """Custom 404 handler"""
    return JSONResponse(
        status_code=404,
        content={
            "detail": "Resource not found",
            "path": str(request.url.path)
        }
    )

@app.exception_handler(500)
async def internal_error_handler(request: Request, exc):
    """Custom 500 handler"""
    logger.error(f"Internal server error: {exc}", exc_info=True)
    
    if settings.is_production:
        return JSONResponse(
            status_code=500,
            content={
                "detail": "Internal server error",
                "request_id": getattr(request.state, "request_id", "unknown")
            }
        )
    else:
        return JSONResponse(
            status_code=500,
            content={
                "detail": str(exc),
                "type": type(exc).__name__
            }
        )


if __name__ == "__main__":
    import uvicorn
    
    # Development server configuration
    uvicorn.run(
        "main_optimized:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.is_development,
        log_level=settings.LOG_LEVEL.lower(),
        access_log=settings.is_development,
        # SSL configuration for development
        ssl_keyfile="certs/key.pem" if settings.is_development else None,
        ssl_certfile="certs/cert.pem" if settings.is_development else None,
    )