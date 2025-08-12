"""
HODOS Marketing Platform - Main Application
"""

import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from core.config import settings
from core.database import engine, Base

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Import routers with error handling
available_routers = []

def safe_import_router(module_path: str, router_name: str = "router"):
    """Safely import a router, logging errors if import fails"""
    try:
        module = __import__(f"api.{module_path}", fromlist=[router_name])
        router = getattr(module, router_name)
        available_routers.append((module_path, router))
        logger.info(f"Successfully imported {module_path}")
    except Exception as e:
        logger.warning(f"Failed to import {module_path}: {e}")

# Import all routers
routers_to_import = [
    "auth",
    "campaigns", 
    "workspaces",
    "ai_content",
    "analytics",
    "platforms",
    "billing",
    "integrations",
    "security",
    "seo",
    "business_profile",
    "email_marketing",
    "messaging",
    "landing_pages",
]

for router_module in routers_to_import:
    safe_import_router(router_module)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events"""
    # Startup
    logger.info("Starting HODOS Marketing Platform...")
    
    # Create database tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    logger.info(f"Successfully imported {len(available_routers)} routers")
    
    yield
    
    # Shutdown
    logger.info("Shutting down HODOS Marketing Platform...")

# Create FastAPI app
app = FastAPI(
    title="HODOS Marketing Platform API",
    version="1.0.0",
    description="AI-powered marketing automation and optimization platform",
    lifespan=lifespan
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include available routers
for module_name, router in available_routers:
    try:
        # Determine prefix based on module name
        prefix = f"/api/{module_name.replace('_', '-')}"
        app.include_router(router, prefix=prefix, tags=[module_name])
        logger.info(f"Mounted router: {prefix}")
    except Exception as e:
        logger.error(f"Failed to mount router {module_name}: {e}")

# Root endpoint
@app.get("/")
async def root():
    return {
        "message": "Welcome to HODOS Marketing Platform API",
        "version": "1.0.0",
        "docs": "/docs",
        "available_endpoints": len(available_routers)
    }

# Health check
@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "environment": settings.ENVIRONMENT,
        "database": "connected",
        "routers_loaded": len(available_routers)
    }

# API info endpoint
@app.get("/api")
async def api_info():
    return {
        "title": "HODOS Marketing Platform API",
        "version": "1.0.0",
        "endpoints": [f"/api/{name.replace('_', '-')}" for name, _ in available_routers]
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main_improved:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )