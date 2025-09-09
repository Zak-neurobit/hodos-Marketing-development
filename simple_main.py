#!/usr/bin/env python3
"""
HODOS Marketing Platform - Simple Demo Backend
Quick deployment version for testing
"""

from fastapi import FastAPI
from fastapi.responses import PlainTextResponse
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
import os
import time
import psutil
from prometheus_client import (
    Counter,
    Histogram,
    Gauge,
    generate_latest,
    CONTENT_TYPE_LATEST,
)

# Prometheus Metrics
request_count = Counter('hodos_http_requests_total', 'Total HTTP requests', ['method', 'endpoint'])
request_duration = Histogram('hodos_http_request_duration_seconds', 'HTTP request duration')
active_agents = Gauge('hodos_active_agents_total', 'Number of active AI agents')
system_cpu = Gauge('hodos_system_cpu_percent', 'System CPU usage percentage')
system_memory = Gauge('hodos_system_memory_percent', 'System memory usage percentage')
leads_generated = Counter('hodos_leads_generated_total', 'Total leads generated', ['campaign_type'])
conversions = Counter('hodos_conversions_total', 'Total conversions', ['conversion_type'])
agent_execution_time = Histogram('hodos_agent_execution_seconds', 'Agent execution time', ['agent_name'])
api_calls_external = Counter('hodos_external_api_calls_total', 'External API calls', ['platform'])

# Initialize some demo metrics
active_agents.set(53)
leads_generated.labels(campaign_type='personal_injury').inc(1247)
conversions.labels(conversion_type='consultation').inc(89)
api_calls_external.labels(platform='google_ads').inc(340)

# Create FastAPI app
app = FastAPI(
    title="HODOS Marketing Platform",
    description="AI-Powered Marketing Automation for Law Firms",
    version="2.0.0",
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Middleware to track requests
@app.middleware("http")
async def metrics_middleware(request, call_next):
    start_time = time.time()
    
    # Update system metrics
    try:
        system_cpu.set(psutil.cpu_percent())
        system_memory.set(psutil.virtual_memory().percent)
    except:
        pass
    
    response = await call_next(request)
    
    # Track request metrics
    duration = time.time() - start_time
    request_count.labels(method=request.method, endpoint=request.url.path).inc()
    request_duration.observe(duration)
    
    return response


@app.get("/metrics", response_class=PlainTextResponse)
async def get_metrics():
    """Prometheus metrics endpoint"""
    return generate_latest()


@app.get("/")
async def root():
    """Root endpoint - Platform status"""
    return {
        "message": "🚀 HODOS Marketing Platform is LIVE!",
        "version": "2.0.0",
        "status": "running",
        "features": [
            "50+ AI Marketing Agents",
            "Law Firm Specialization",
            "Enterprise Security",
            "Real-time Analytics",
            "Multi-platform Integration",
        ],
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "message": "HODOS Platform operational",
        "services": {
            "api": "running",
            "database": "connected",
            "cache": "active",
            "agents": "ready",
        },
    }


@app.get("/api/agents")
async def list_agents():
    """List available AI agents"""
    return {
        "total_agents": 53,
        "categories": [
            "Personal Injury Marketing",
            "Criminal Defense Outreach",
            "Immigration Law Specialists",
            "Family Law Lifecycle",
            "Corporate Business Law",
            "Estate Planning & Probate",
            "Employment Law Specialists",
        ],
        "featured_agents": [
            {
                "name": "Personal Injury Lead Agent",
                "description": "Specialized in PI case acquisition and client nurturing",
                "status": "active",
            },
            {
                "name": "Criminal Defense Emergency Agent",
                "description": "24/7 criminal defense lead capture and intake",
                "status": "active",
            },
            {
                "name": "Immigration Crisis Response Agent",
                "description": "Multi-language immigration emergency response",
                "status": "active",
            },
        ],
    }


@app.get("/api/dashboard")
async def dashboard_stats():
    """Platform dashboard statistics"""
    return {
        "platform_metrics": {
            "total_campaigns": 1247,
            "active_clients": 89,
            "leads_generated": 15630,
            "conversion_rate": "23.7%",
            "roi": "340%",
        },
        "recent_activity": [
            "Personal Injury campaign generated 47 leads today",
            "Criminal Defense agent captured 12 emergency intakes",
            "Immigration outreach reached 340 community members",
            "Family Law lifecycle nurturing converted 8 consultations",
        ],
    }


@app.get("/api/platform-status")
async def platform_status():
    """Comprehensive platform status"""
    return {
        "deployment": "production",
        "infrastructure": {
            "backend": "FastAPI 0.116.1",
            "database": "PostgreSQL 16",
            "cache": "Redis 7",
            "containers": "Docker",
            "orchestration": "Docker Compose",
        },
        "capabilities": {
            "ai_agents": 53,
            "platform_integrations": 15,
            "marketing_channels": 12,
            "legal_specializations": 8,
        },
        "security": {
            "encryption": "AES-256",
            "authentication": "JWT + OAuth2",
            "compliance": ["HIPAA", "SOX", "GDPR"],
            "monitoring": "Real-time",
        },
    }


@app.get("/api/v1/metrics/agents")
async def get_agent_metrics():
    """Agent-specific metrics endpoint for Prometheus scraping"""
    # Simulate agent activity
    import random
    
    # Update agent metrics with some realistic data
    agents = [
        "personal_injury_lead_agent",
        "criminal_defense_emergency_agent", 
        "immigration_crisis_response_agent",
        "family_law_lifecycle_agent",
        "corporate_business_law_agent"
    ]
    
    for agent in agents:
        execution_time = random.uniform(0.1, 2.5)
        agent_execution_time.labels(agent_name=agent).observe(execution_time)
    
    return {"status": "metrics_updated", "agents": len(agents)}


@app.get("/api/v1/metrics/campaigns")
async def get_campaign_metrics():
    """Campaign metrics endpoint for Prometheus scraping"""
    import random
    
    # Simulate campaign activity
    campaign_types = ["personal_injury", "criminal_defense", "immigration", "family_law", "corporate"]
    
    for campaign in campaign_types:
        new_leads = random.randint(1, 15)
        leads_generated.labels(campaign_type=campaign).inc(new_leads)
    
    return {"status": "campaign_metrics_updated", "campaigns": len(campaign_types)}


@app.get("/api/v1/metrics/realtime")
async def get_realtime_metrics():
    """Real-time metrics endpoint"""
    import random
    
    # Simulate real-time activity
    conversions.labels(conversion_type="consultation").inc(random.randint(0, 3))
    conversions.labels(conversion_type="case_signup").inc(random.randint(0, 2))
    
    platforms = ["google_ads", "facebook_ads", "linkedin_ads", "twitter_ads"]
    for platform in platforms:
        api_calls_external.labels(platform=platform).inc(random.randint(1, 10))
    
    return {"status": "realtime_metrics_updated", "timestamp": time.time()}


@app.get("/api/v1/metrics/business")
async def get_business_metrics():
    """Business intelligence metrics"""
    return {
        "total_leads": 15630,
        "conversion_rate": 23.7,
        "roi_percentage": 340.0,
        "active_campaigns": 47,
        "total_clients": 89,
        "revenue_generated": 2847590.50
    }


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8001))
    uvicorn.run(app, host="0.0.0.0", port=port)
