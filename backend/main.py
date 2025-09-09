import asyncio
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
    ar_vr_preview,
    attribution,
    audio_advertising,
    audit,
    auth,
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
    law_firm,
    law_firm_analytics_dashboard,
    law_firm_comprehensive,
    localization,
    marketing_automation,
    marketplace,
    messaging,
    metrics,
    metrics_endpoint,
    mfa,
    ml_endpoints,
    ml_monitoring,
    optimization,
    platforms,
    platforms_extended,
    realtime_dashboard,
    reporting,
    retargeting,
    security,
    seo,
    session_auth,
    transparency,
    usage_analytics,
    usage_billing,
    voice_commands,
    voice_control,
    webhooks,
    white_label,
    workspaces,
)
from api.v1 import linkedin_ads, monitoring, realtime_analytics, tiktok_ads, websocket
from api.v1.endpoints import ghl, youtube_ads
from core.config_secure import settings
from core.database import init_db
from core.monitoring import init_monitoring
from core.openapi import OpenAPIConfig
from core.websocket import manager

# Import middleware and services at module level to avoid blocking imports
# during startup
try:
    from core.audit_middleware import AuditMiddleware
except ImportError:
    logger.warning("Audit middleware not available")
    AuditMiddleware = None

try:
    from core.localization_middleware import LocalizationMiddleware
except ImportError:
    logger.warning("Localization middleware not available")
    LocalizationMiddleware = None

try:
    from core.consolidated_rate_limiter import rate_limit_middleware, rate_limiter
except ImportError:
    logger.warning("Rate limiter not available")
    rate_limit_middleware = None
    rate_limiter = None

try:
    from core.security import SecurityHeaders
except ImportError:
    logger.warning("Security headers not available")
    SecurityHeaders = None

# Import comprehensive security middleware
try:
    from core.security_middleware import (
        ComprehensiveSecurityMiddleware,
        SecurityEvent,
        SecurityLogger,
        validate_security_configuration,
    )
except ImportError:
    logger.warning("Comprehensive security middleware not available")
    ComprehensiveSecurityMiddleware = None
    validate_security_configuration = None
    SecurityLogger = None
    SecurityEvent = None

try:
    from services.realtime_analytics_service import realtime_analytics_service
except ImportError:
    logger.warning("Real-time analytics service not available")
    realtime_analytics_service = None

try:
    from services.usage_analytics_service import UsageMetric, usage_analytics_service
except ImportError:
    logger.warning("Usage analytics service not available")
    usage_analytics_service = None
    UsageMetric = None

try:
    from services.webhook_service import webhook_service
except ImportError:
    logger.warning("Webhook service not available")
    webhook_service = None

try:
    from services.notification_service import notification_service
except ImportError:
    logger.warning("Notification service not available")
    notification_service = None

try:
    from core.audit_logger import audit_logger
except ImportError:
    logger.warning("Audit logger not available")
    audit_logger = None

try:
    from core.session_cleanup import session_cleanup_service
    from core.session_middleware import SessionMiddleware
except ImportError:
    logger.warning("Session management not available")
    SessionMiddleware = None
    session_cleanup_service = None

try:
    from core.api_gateway import APIGatewayMiddleware, api_key_manager
except ImportError:
    logger.warning("API gateway not available")
    APIGatewayMiddleware = None
    api_key_manager = None

try:
    from core.security_headers_middleware import SecurityHeadersMiddleware
except ImportError:
    logger.warning("Security headers middleware not available")
    SecurityHeadersMiddleware = None

try:
    from core.ddos_protection import DDoSProtectionMiddleware
except ImportError:
    logger.warning("DDoS protection middleware not available")
    DDoSProtectionMiddleware = None


# Service name constants
REALTIME_ANALYTICS_NAME = "Real-time Analytics"
WEBHOOK_SERVICE_NAME = "Webhook Service"
NOTIFICATION_SERVICE_NAME = "Notification Service"
RATE_LIMITER_NAME = "Rate Limiter"
USAGE_ANALYTICS_NAME = "Usage Analytics"
AUDIT_LOGGER_NAME = "Audit Logger"
WEBSOCKET_MANAGER_NAME = "WebSocket Manager"

# HTTP status codes
HTTP_BAD_REQUEST = 400


async def initialize_optional_services():
    """Initialize optional services in parallel."""
    logger.info("Initializing services...")

    # Validate security configuration first
    if validate_security_configuration:
        security_issues = validate_security_configuration()
        if security_issues:
            logger.warning(f"Security configuration issues detected: {security_issues}")
            if settings.ENVIRONMENT == "production":
                logger.error(
                    "Production security issues must be resolved before startup",
                )
                # In production, you might want to fail here
        else:
            logger.info("✅ Security configuration validated successfully")

    service_configs = [
        (realtime_analytics_service, REALTIME_ANALYTICS_NAME),
        (webhook_service, WEBHOOK_SERVICE_NAME),
        (notification_service, NOTIFICATION_SERVICE_NAME),
        (rate_limiter, RATE_LIMITER_NAME),
        (usage_analytics_service, USAGE_ANALYTICS_NAME),
        (audit_logger, AUDIT_LOGGER_NAME),
        (session_cleanup_service, "Session Cleanup Service"),
    ]

    service_tasks = [
        safe_initialize_service(service, name) for service, name in service_configs
    ]

    # Wait for all services to initialize (or timeout/fail)
    results = await asyncio.gather(*service_tasks, return_exceptions=True)

    # Log results
    for result, (_, service_name) in zip(results, service_configs, strict=True):
        if isinstance(result, Exception):
            logger.error(f"Service {service_name} initialization failed: {result}")
        elif result:
            logger.info(f"Service {service_name} initialized successfully")
        else:
            logger.warning(f"Service {service_name} initialization skipped or failed")


async def shutdown_services():
    """Shutdown services in reverse order."""
    logger.info("Starting shutdown sequence...")

    shutdown_tasks = [
        safe_shutdown_service(session_cleanup_service, "Session Cleanup Service"),
        safe_shutdown_service(webhook_service, WEBHOOK_SERVICE_NAME),
        safe_shutdown_service(notification_service, NOTIFICATION_SERVICE_NAME),
        safe_shutdown_service(realtime_analytics_service, REALTIME_ANALYTICS_NAME),
        safe_shutdown_service(manager, WEBSOCKET_MANAGER_NAME),
    ]

    await asyncio.gather(*shutdown_tasks, return_exceptions=True)

    # Close database connections
    try:
        from core.database import db_manager

        await db_manager.close()
        logger.info("Database connections closed")
    except Exception as e:
        logger.error(f"Error closing database: {e}")


async def safe_initialize_service(service, service_name: str, timeout: int = 30):
    """Safely initialize a service with timeout and error handling."""
    if service is None:
        logger.warning(f"{service_name} is not available, skipping initialization")
        return False

    try:
        # Check if service is already initialized
        if hasattr(service, "_initialized") and service._initialized:
            logger.info(f"{service_name} already initialized")
            return True

        logger.info(f"Initializing {service_name}...")
        await asyncio.wait_for(service.initialize(), timeout=timeout)
        logger.info(f"{service_name} initialized successfully")
        return True
    except TimeoutError:
        logger.error(f"{service_name} initialization timed out after {timeout}s")
        return False
    except Exception as e:
        logger.error(f"Failed to initialize {service_name}: {e}")
        return False


async def safe_shutdown_service(service, service_name: str, timeout: int = 10):
    """Safely shutdown a service with timeout and error handling."""
    if service is None:
        return

    try:
        if hasattr(service, "shutdown"):
            logger.info(f"Shutting down {service_name}...")
            await asyncio.wait_for(service.shutdown(), timeout=timeout)
            logger.info(f"{service_name} shutdown successfully")
    except TimeoutError:
        logger.error(f"{service_name} shutdown timed out after {timeout}s")
    except Exception as e:
        logger.error(f"Error shutting down {service_name}: {e}")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Application lifespan with non-blocking initialization and error handling."""
    logger.info("Starting up HODOS Marketing API...")

    try:
        # Initialize monitoring and logging (non-blocking)
        logger.info("Initializing monitoring...")
        init_monitoring()

        # Initialize database with timeout
        logger.info("Initializing database...")
        try:
            await asyncio.wait_for(init_db(), timeout=60)  # 1 minute timeout for DB
            logger.info("Database initialized successfully")
        except TimeoutError:
            logger.error("Database initialization timed out")
            raise
        except Exception as e:
            logger.error(f"Database initialization failed: {e}")
            raise

        # Initialize WebSocket manager
        logger.info("Initializing WebSocket manager...")
        try:
            await asyncio.wait_for(manager.initialize(), timeout=10)
            logger.info("WebSocket manager initialized successfully")
        except Exception as e:
            logger.error(f"WebSocket manager initialization failed: {e}")
            # Continue without WebSocket manager - not critical

        # Initialize optional services
        await initialize_optional_services()

        # Initialize security middleware if available
        if _security_middleware_instance:
            try:
                logger.info("Initializing comprehensive security middleware...")
                await _security_middleware_instance.initialize()
                logger.info("✅ Security middleware initialized successfully")
            except Exception as e:
                logger.error(f"❌ Security middleware initialization failed: {e}")
                # Continue startup but log the failure

        logger.info("HODOS Marketing API startup completed")

        yield

    except Exception as e:
        logger.error(f"Critical startup error: {e}")
        raise

    finally:
        await shutdown_services()
        logger.info("HODOS Marketing API shutdown completed")


app = FastAPI(
    title="HODOS Marketing API",
    description="AI-Powered Marketing Automation Platform",
    version="1.0.0",
    lifespan=lifespan,
    docs_url=None,  # Disable default docs to use custom
    redoc_url=None,  # Disable default redoc to use custom
    openapi_url=None,  # Disable default openapi to use custom
)

# CORS middleware - must be added first for security
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Smart Input Validation Middleware - context-aware validation that prevents
# false positives
try:
    from core.smart_input_validation import SmartInputValidationMiddleware

    app.add_middleware(
        SmartInputValidationMiddleware,
        strict_mode=settings.ENVIRONMENT == "production",
    )
    logger.info(
        "✅ Smart input validation middleware enabled "
        "(allows legitimate business text)",
    )
except ImportError:
    logger.warning("⚠️ Smart input validation middleware not available")
    # Fallback to old validation if smart validation fails
    try:
        from core.smart_input_validation import InputValidationMiddleware

        app.add_middleware(
            InputValidationMiddleware,
            strict_mode=settings.ENVIRONMENT == "production",
        )
        logger.info("✅ Fallback input validation middleware enabled")
    except ImportError:
        logger.warning("⚠️ No input validation middleware available")

# Comprehensive Security Middleware - replaces individual security components
if ComprehensiveSecurityMiddleware:
    security_middleware = ComprehensiveSecurityMiddleware(app)
    app.add_middleware(ComprehensiveSecurityMiddleware)
    logger.info("✅ Comprehensive security middleware enabled")

    # Schedule security middleware initialization
    async def init_security_middleware():
        await security_middleware.initialize()
        logger.info("Security middleware components initialized")

    # Add to the lifespan initialization
    _security_middleware_instance = security_middleware
else:
    logger.warning(
        "⚠️ Comprehensive security middleware not available - using fallback security",
    )
    _security_middleware_instance = None

    # Fallback to individual security middleware components
    if SecurityHeaders:
        app.add_middleware(SecurityHeaders)
        logger.info("Fallback security headers middleware enabled")
    else:
        logger.warning("Security headers middleware not available")

    if rate_limit_middleware:
        app.middleware("http")(rate_limit_middleware)
        logger.info("Fallback rate limiting middleware enabled")
    else:
        logger.warning("Rate limiting middleware not available")

# Session middleware - after security middleware for cookie handling
if SessionMiddleware:
    app.add_middleware(SessionMiddleware)
    logger.info("✅ Session middleware enabled")
else:
    logger.warning("⚠️ Session middleware not available")

# Audit middleware - independent of security middleware
if AuditMiddleware:
    app.add_middleware(AuditMiddleware)
    logger.info("Audit middleware enabled")
else:
    logger.warning("Audit middleware not available")

# Localization middleware - independent of security middleware
if LocalizationMiddleware:
    app.add_middleware(LocalizationMiddleware)
    logger.info("Localization middleware enabled")
else:
    logger.warning("Localization middleware not available")

# API Gateway middleware - centralized API management and security
if APIGatewayMiddleware:
    app.add_middleware(APIGatewayMiddleware)
    logger.info(
        "✅ API Gateway middleware enabled - request signing, API keys, rate limiting active",
    )
else:
    logger.warning("⚠️ API Gateway middleware not available")

# Security Headers middleware - adds all security headers to responses
if SecurityHeadersMiddleware:
    app.add_middleware(SecurityHeadersMiddleware)
    logger.info("✅ Security headers middleware enabled - all responses protected")
else:
    logger.warning("⚠️ Security headers middleware not available")

# DDoS Protection middleware - advanced rate limiting and attack mitigation
if DDoSProtectionMiddleware:
    app.add_middleware(DDoSProtectionMiddleware)
    logger.info(
        "✅ DDoS protection enabled - IP-based rate limiting with exponential backoff",
    )
else:
    logger.warning("⚠️ DDoS protection middleware not available")


# Request tracking middleware
@app.middleware("http")
async def track_requests(request, call_next):
    import time

    start_time = time.time()

    # Process request
    response = await call_next(request)

    # Track metrics
    duration = time.time() - start_time

    try:
        # Import monitoring metrics safely
        from core.monitoring import api_request_duration, api_requests_total

        # Update Prometheus metrics
        api_requests_total.labels(
            method=request.method,
            endpoint=request.url.path,
            status="success" if response.status_code < HTTP_BAD_REQUEST else "error",
        ).inc()

        api_request_duration.labels(
            method=request.method,
            endpoint=request.url.path,
        ).observe(duration)
    except ImportError:
        # Monitoring not available, skip metrics
        pass
    except Exception as e:
        logger.error(f"Error updating request metrics: {e}")

    # Add response headers
    response.headers["X-Process-Time"] = str(duration)

    # Track usage analytics if available
    try:
        if (
            usage_analytics_service
            and UsageMetric
            and response.status_code < HTTP_BAD_REQUEST
            and hasattr(request.state, "workspace_id")
        ):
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
    except Exception as e:
        logger.error(f"Error tracking usage analytics: {e}")

    return response


app.include_router(auth.router, prefix="/api/v1/auth", tags=["auth"])
app.include_router(session_auth.router, prefix="/api/v1/session", tags=["session-auth"])
app.include_router(workspaces.router, prefix="/api/v1/workspaces", tags=["workspaces"])
app.include_router(metrics_endpoint.router, tags=["monitoring"])
app.include_router(campaigns.router, prefix="/api/v1/campaigns", tags=["campaigns"])
app.include_router(ai_content.router, prefix="/api/v1/ai", tags=["ai"])
app.include_router(analytics.router, prefix="/api/v1/analytics", tags=["analytics"])
app.include_router(ai_agents.router, prefix="/api/v1/agents", tags=["ai-agents"])
app.include_router(ai_content_v2.router, prefix="/api/v2/ai", tags=["ai-v2"])
app.include_router(platforms.router, prefix="/api/v1/platforms", tags=["platforms"])
app.include_router(
    optimization.router,
    prefix="/api/v1/optimization",
    tags=["optimization"],
)
app.include_router(
    analytics_v2.router,
    prefix="/api/v2/analytics",
    tags=["analytics-v2"],
)
app.include_router(
    white_label.router,
    prefix="/api/v1/white-label",
    tags=["white-label"],
)
app.include_router(billing.router, prefix="/api/v1/billing", tags=["billing"])
app.include_router(
    auth_enhanced.router,
    prefix="/api/v1/auth-enhanced",
    tags=["auth-enhanced"],
)
app.include_router(
    ai_advanced.router,
    prefix="/api/v1/ai-advanced",
    tags=["ai-advanced"],
)
app.include_router(
    integrations.router,
    prefix="/api/v1/integrations",
    tags=["integrations"],
)
app.include_router(security.router, prefix="/api/v1/security", tags=["security"])
app.include_router(seo.router, prefix="/api/v1/seo", tags=["seo"])
app.include_router(
    business_profile.router,
    prefix="/api/v1/business-profile",
    tags=["business-profile"],
)
app.include_router(
    email_marketing.router,
    prefix="/api/v1/email",
    tags=["email-marketing"],
)
app.include_router(
    platforms_extended.router,
    prefix="/api/v1/platforms-extended",
    tags=["platforms-extended"],
)
app.include_router(messaging.router, prefix="/api/v1/messaging", tags=["messaging"])
app.include_router(
    landing_pages.router,
    prefix="/api/v1/landing-pages",
    tags=["landing-pages"],
)
app.include_router(
    influencer_marketing.router,
    prefix="/api/v1/influencer-marketing",
    tags=["influencer-marketing"],
)
app.include_router(
    conversion_tracking.router,
    prefix="/api/v1/conversion-tracking",
    tags=["conversion-tracking"],
)
app.include_router(
    marketing_automation.router,
    prefix="/api/v1/marketing-automation",
    tags=["marketing-automation"],
)
app.include_router(
    competitor_analysis.router,
    prefix="/api/v1/competitor-analysis",
    tags=["competitor-analysis"],
)
app.include_router(
    customer_data_platform.router,
    prefix="/api/v1/cdp",
    tags=["customer-data-platform"],
)
app.include_router(
    audio_advertising.router,
    prefix="/api/v1/audio",
    tags=["audio-advertising"],
)

# WebSocket endpoints
app.include_router(websocket.router, prefix="/api/v1", tags=["websocket"])

# Monitoring endpoints
app.include_router(monitoring.router, prefix="/api/v1/monitoring", tags=["monitoring"])

# Metrics endpoints for Prometheus
app.include_router(metrics.router, tags=["metrics"])

# TikTok Ads endpoints
app.include_router(tiktok_ads.router, prefix="/api/v1/tiktok", tags=["tiktok-ads"])

# LinkedIn Ads endpoints
app.include_router(
    linkedin_ads.router,
    prefix="/api/v1/linkedin",
    tags=["linkedin-ads"],
)

# GoHighLevel CRM endpoints (consolidated SMS + Email + CRM)
app.include_router(ghl.router, prefix="/api/v1/ghl", tags=["gohighlevel"])

# YouTube Ads endpoints

app.include_router(youtube_ads.router, prefix="/api/v1/youtube", tags=["youtube-ads"])

# ML endpoints

app.include_router(ml_endpoints.router, prefix="/api/v1/ml", tags=["ml-predictions"])

# Documentation endpoints
app.include_router(documentation.router, tags=["documentation"])

# MFA endpoints
app.include_router(mfa.router, prefix="/api/v1/mfa", tags=["mfa"])

# Attribution endpoints
app.include_router(
    attribution.router,
    prefix="/api/v1/attribution",
    tags=["attribution"],
)

# Advanced Retargeting endpoints
app.include_router(
    retargeting.router,
    prefix="/api/v1/retargeting",
    tags=["retargeting"],
)

# Cache monitoring endpoints
app.include_router(cache_monitoring.router, tags=["cache"])

# Real-time dashboard endpoints
app.include_router(realtime_dashboard.router, tags=["realtime"])

# Real-time analytics WebSocket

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

# Law Firm Management endpoints
app.include_router(law_firm.router, prefix="/api/v1", tags=["law-firms"])
app.include_router(law_firm_comprehensive.router, prefix="/api/v1", tags=["law-firms-comprehensive"])
app.include_router(law_firm_analytics_dashboard.router, prefix="/api/v1", tags=["law-firm-analytics"])

# Case Value Prediction endpoints
app.include_router(case_value_prediction.router, tags=["case-prediction"])

# Conflict Management endpoints
app.include_router(conflict_management.router, tags=["conflict-management"])
app.include_router(conflict_analytics.router, prefix="/api/v1", tags=["conflict-analytics"])
app.include_router(conflict_integration.router, prefix="/api/v1", tags=["conflict-integration"])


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
