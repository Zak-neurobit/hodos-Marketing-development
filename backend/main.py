from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger

from api import auth, campaigns, workspaces, ai_content, analytics, ai_agents, ai_content_v2, platforms, optimization, analytics_v2, white_label, billing, auth_enhanced, ai_advanced, integrations, security, seo, business_profile, email_marketing, platforms_extended, messaging, landing_pages, influencer_marketing, conversion_tracking, marketing_automation, competitor_analysis, customer_data_platform, audio_advertising
from core.config import settings
from core.database import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting up HODOS Marketing API...")
    await init_db()
    yield
    logger.info("Shutting down...")


app = FastAPI(
    title="HODOS Marketing API",
    description="AI-Powered Marketing Automation Platform",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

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


@app.get("/")
async def root():
    return {
        "message": "Welcome to HODOS Marketing API",
        "docs": "/docs",
        "health": "/health"
    }


@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "service": "hodos-marketing-api",
        "version": "1.0.0"
    }