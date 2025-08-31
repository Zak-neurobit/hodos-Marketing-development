from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.docs import get_redoc_html
from fastapi.responses import HTMLResponse
from loguru import logger

from api import (
    ai_advanced,
    ai_agents,
    ai_content,
    ai_content_v2,
    analytics,
    analytics_v2,
    ar_vr_preview,
    attribution,
    audio_advertising,
    audit,
    auth,
    auth_enhanced,
    billing,
    business_profile,
    cache_monitoring,
    campaigns,
    competitor_analysis,
    content_moderation,
    conversion_tracking,
    customer_data_platform,
    documentation,
    email_marketing,
    fraud_detection,
    gdpr,
    influencer_marketing,
    integrations,
    landing_pages,
    localization,
    marketing_automation,
    marketplace,
    messaging,
    mfa,
    ml_monitoring,
    optimization,
    platforms,
    platforms_extended,
    realtime_dashboard,
    reporting,
    retargeting,
    security,
    seo,
    transparency,
    usage_analytics,
    usage_billing,
    voice_commands,
    voice_control,
    webhooks,
    white_label,
    workspaces,
)
from api.v1 import linkedin_ads, monitoring, tiktok_ads, websocket
from api.v1.endpoints import ghl
from core.config_secure import settings
from core.database import init_db
from core.monitoring import init_monitoring
from core.openapi import OpenAPIConfig
from core.websocket import manager


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting up HODOS Marketing API...")
    # Initialize monitoring and logging
    init_monitoring()
    # Initialize database
    await init_db()
    # Initialize WebSocket manager
    await manager.initialize()
    # Initialize real-time analytics
    from services.realtime_analytics_service import realtime_analytics_service
    await realtime_analytics_service.initialize()
    # Initialize webhook service
    from services.webhook_service import webhook_service
    await webhook_service.initialize()
    # Initialize rate limiter
    from core.rate_limiter import rate_limiter
    await rate_limiter.initialize()
    # Initialize usage analytics
    from services.usage_analytics_service import usage_analytics_service
    await usage_analytics_service.initialize()
    # Initialize audit logger
    from core.audit_logger import audit_logger
    await audit_logger.initialize()
    yield
    logger.info("Shutting down...")
    # Cleanup webhook service
    await webhook_service.shutdown()
    # Cleanup real-time analytics
    await realtime_analytics_service.shutdown()
    # Cleanup WebSocket connections
    await manager.shutdown()


app = FastAPI(
    title="HODOS Marketing API",
    description="AI-Powered Marketing Automation Platform",
    version="1.0.0",
    lifespan=lifespan,
    docs_url=None,  # Disable default docs to use custom
    redoc_url=None,  # Disable default redoc to use custom
    openapi_url=None,  # Disable default openapi to use custom
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Security headers middleware - must be added after CORS
from core.security import SecurityHeaders

app.add_middleware(SecurityHeaders)

# Audit middleware - must be added after CORS
from core.audit_middleware import AuditMiddleware

app.add_middleware(AuditMiddleware)

# Localization middleware
from core.localization_middleware import LocalizationMiddleware

app.add_middleware(LocalizationMiddleware)

# Rate limiting middleware
from core.rate_limiter import rate_limit_middleware

app.middleware("http")(rate_limit_middleware)

# Request tracking middleware
@app.middleware("http")
async def track_requests(request, call_next):
    import time

    from core.monitoring import api_request_duration, api_requests_total
    from services.usage_analytics_service import UsageMetric, usage_analytics_service

    start_time = time.time()

    # Process request
    response = await call_next(request)

    # Track metrics
    duration = time.time() - start_time

    # Update Prometheus metrics
    api_requests_total.labels(
        method=request.method,
        endpoint=request.url.path,
        status="success" if response.status_code < 400 else "error",
    ).inc()

    api_request_duration.labels(
        method=request.method,
        endpoint=request.url.path,
    ).observe(duration)

    # Add response headers
    response.headers["X-Process-Time"] = str(duration)

    # Track usage analytics
    if response.status_code < 400 and hasattr(request.state, "workspace_id"):
        await usage_analytics_service.track_usage(
            workspace_id=request.state.workspace_id,
            metric=UsageMetric.API_CALLS,
            value=1,
            metadata={
                "endpoint": request.url.path,
                "method": request.method,
                "duration": duration,
            },
        )

    return response

app.include_router(auth.router, prefix="/api/v1/auth", tags=["auth"])
app.include_router(workspaces.router, prefix="/api/v1/workspaces", tags=["workspaces"])
app.include_router(campaigns.router, prefix="/api/v1/campaigns", tags=["campaigns"])
app.include_router(ai_content.router, prefix="/api/v1/ai", tags=["ai"])
app.include_router(analytics.router, prefix="/api/v1/analytics", tags=["analytics"])
app.include_router(ai_agents.router, prefix="/api/v1/agents", tags=["ai-agents"])
app.include_router(ai_content_v2.router, prefix="/api/v2/ai", tags=["ai-v2"])
app.include_router(platforms.router, prefix="/api/v1/platforms", tags=["platforms"])
app.include_router(optimization.router, prefix="/api/v1/optimization", tags=["optimization"])
app.include_router(analytics_v2.router, prefix="/api/v2/analytics", tags=["analytics-v2"])
app.include_router(white_label.router, prefix="/api/v1/white-label", tags=["white-label"])
app.include_router(billing.router, prefix="/api/v1/billing", tags=["billing"])
app.include_router(auth_enhanced.router, prefix="/api/v1/auth-enhanced", tags=["auth-enhanced"])
app.include_router(ai_advanced.router, prefix="/api/v1/ai-advanced", tags=["ai-advanced"])
app.include_router(integrations.router, prefix="/api/v1/integrations", tags=["integrations"])
app.include_router(security.router, prefix="/api/v1/security", tags=["security"])
app.include_router(seo.router, prefix="/api/v1/seo", tags=["seo"])
app.include_router(business_profile.router, prefix="/api/v1/business-profile", tags=["business-profile"])
app.include_router(email_marketing.router, prefix="/api/v1/email", tags=["email-marketing"])
app.include_router(platforms_extended.router, prefix="/api/v1/platforms-extended", tags=["platforms-extended"])
app.include_router(messaging.router, prefix="/api/v1/messaging", tags=["messaging"])
app.include_router(landing_pages.router, prefix="/api/v1/landing-pages", tags=["landing-pages"])
app.include_router(influencer_marketing.router, prefix="/api/v1/influencer-marketing", tags=["influencer-marketing"])
app.include_router(conversion_tracking.router, prefix="/api/v1/conversion-tracking", tags=["conversion-tracking"])
app.include_router(marketing_automation.router, prefix="/api/v1/marketing-automation", tags=["marketing-automation"])
app.include_router(competitor_analysis.router, prefix="/api/v1/competitor-analysis", tags=["competitor-analysis"])
app.include_router(customer_data_platform.router, prefix="/api/v1/cdp", tags=["customer-data-platform"])
app.include_router(audio_advertising.router, prefix="/api/v1/audio", tags=["audio-advertising"])

# WebSocket endpoints
app.include_router(websocket.router, prefix="/api/v1", tags=["websocket"])

# Monitoring endpoints
app.include_router(monitoring.router, prefix="/api/v1/monitoring", tags=["monitoring"])

# TikTok Ads endpoints
app.include_router(tiktok_ads.router, prefix="/api/v1/tiktok", tags=["tiktok-ads"])

# LinkedIn Ads endpoints
app.include_router(linkedin_ads.router, prefix="/api/v1/linkedin", tags=["linkedin-ads"])

# GoHighLevel CRM endpoints (consolidated SMS + Email + CRM)
app.include_router(ghl.router, prefix="/api/v1/ghl", tags=["gohighlevel"])

# YouTube Ads endpoints
from api.v1.endpoints import youtube_ads

app.include_router(youtube_ads.router, prefix="/api/v1/youtube", tags=["youtube-ads"])

# ML endpoints
from api import ml_endpoints

app.include_router(ml_endpoints.router, prefix="/api/v1/ml", tags=["ml-predictions"])

# Documentation endpoints
app.include_router(documentation.router, tags=["documentation"])

# MFA endpoints
app.include_router(mfa.router, prefix="/api/v1/mfa", tags=["mfa"])

# Attribution endpoints
app.include_router(attribution.router, prefix="/api/v1/attribution", tags=["attribution"])

# Advanced Retargeting endpoints
app.include_router(retargeting.router, prefix="/api/v1/retargeting", tags=["retargeting"])

# Cache monitoring endpoints
app.include_router(cache_monitoring.router, tags=["cache"])

# Real-time dashboard endpoints
app.include_router(realtime_dashboard.router, tags=["realtime"])

# Real-time analytics WebSocket
from api.v1 import realtime_analytics

app.include_router(realtime_analytics.router, prefix="/api/v1", tags=["realtime-ws"])

# Webhook endpoints
app.include_router(webhooks.router, tags=["webhooks"])

# Usage analytics endpoints
app.include_router(usage_analytics.router, tags=["usage-analytics"])

# Audit endpoints
app.include_router(audit.router, tags=["audit"])

# GDPR endpoints
app.include_router(gdpr.router, tags=["gdpr"])

# Content moderation endpoints
app.include_router(content_moderation.router, tags=["moderation"])

# Reporting endpoints
app.include_router(reporting.router, tags=["reporting"])

# Fraud detection endpoints
app.include_router(fraud_detection.router, tags=["fraud-detection"])

# ML monitoring endpoints
app.include_router(ml_monitoring.router, tags=["ml-monitoring"])

# Localization endpoints
app.include_router(localization.router, tags=["localization"])

# Marketplace endpoints
app.include_router(marketplace.router, tags=["marketplace"])

# Usage-based billing endpoints
app.include_router(usage_billing.router, tags=["usage-billing"])

# Blockchain transparency endpoints
app.include_router(transparency.router, tags=["transparency"])

# Voice commands endpoints
app.include_router(voice_commands.router, tags=["voice-commands"])

# Enhanced Voice Control endpoints with Hey HODOS
app.include_router(voice_control.router, tags=["voice-control"])

# AR/VR preview endpoints
app.include_router(ar_vr_preview.router, tags=["ar-vr-preview"])


@app.get("/")
async def root():
    return {
        "message": "Welcome to HODOS Marketing API",
        "docs": "/docs",
        "health": "/health",
    }


@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "service": "hodos-marketing-api",
        "version": "1.0.0",
    }


# Custom OpenAPI configuration
def custom_openapi():
    return OpenAPIConfig.custom_openapi(app)


app.openapi = custom_openapi


# Custom documentation endpoints
@app.get("/docs", response_class=HTMLResponse, include_in_schema=False)
async def custom_swagger_ui_html():
    return OpenAPIConfig.get_custom_swagger_ui_html(
        openapi_url="/api/docs/openapi.json",
        title="HODOS Marketing API - Swagger UI",
    )


@app.get("/redoc", response_class=HTMLResponse, include_in_schema=False)
async def redoc_html():
    return get_redoc_html(
        openapi_url="/api/docs/openapi.json",
        title="HODOS Marketing API - ReDoc",
    )
