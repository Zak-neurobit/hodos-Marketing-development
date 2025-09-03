#!/usr/bin/env python3
"""Minimal test server for production validation testing."""

import asyncio
import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="HODOS Test Server",
    description="Minimal server for production validation testing",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return {"message": "HODOS Test Server Running", "status": "healthy"}

@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "hodos-test-server", "version": "1.0.0"}

# Basic endpoints for testing
@app.post("/api/v1/auth/register")
async def register():
    return {"message": "Registration endpoint", "status": "mock_success"}

@app.post("/api/v1/auth/login")
async def login():
    return {"message": "Login endpoint", "status": "mock_success", "token": "mock_token"}

@app.post("/api/v1/business-profile")
async def create_profile():
    return {"message": "Profile created", "id": "test_profile_123"}

@app.post("/api/v1/campaigns")
async def create_campaign():
    return {"message": "Campaign created", "id": "test_campaign_123"}

@app.post("/api/v1/optimization/campaigns/1")
async def optimize_campaign():
    return {"message": "Campaign optimized", "status": "optimized"}

@app.get("/api/v1/analytics/revenue")
async def get_revenue():
    return {"revenue": 50000, "currency": "USD", "period": "monthly"}

@app.get("/api/v1/conversion-tracking/summary")
async def conversion_summary():
    return {"conversions": 125, "rate": 5.2, "period": "monthly"}

@app.get("/api/v1/campaigns")
async def get_campaigns():
    return {"campaigns": [{"id": "1", "name": "Test Campaign", "status": "active"}]}

@app.get("/api/v1/analytics/dashboard")
async def analytics_dashboard():
    return {"metrics": {"users": 1000, "revenue": 50000, "conversions": 125}}

@app.get("/api/v1/platforms")
async def get_platforms():
    return {"platforms": ["google_ads", "facebook_ads", "linkedin_ads"]}

@app.get("/api/v1/agents/chat")
async def chat_agent():
    return {"message": "Chat agent available", "status": "ready"}

# Security endpoints
@app.post("/api/v1/legal/compliance/check")
async def compliance_check():
    return {"compliant": True, "issues": [], "jurisdiction": "california"}

@app.post("/api/v1/legal/conflicts/check")
async def conflict_check():
    return {"conflict_found": False, "status": "clear"}

# Business process endpoints
@app.post("/api/v1/sales/leads")
async def create_lead():
    return {"lead_id": "test_lead_123", "status": "qualified"}

@app.post("/api/v1/billing/calculate")
async def calculate_billing():
    return {"amount": 299.99, "currency": "USD", "period": "monthly"}

@app.post("/api/v1/onboarding/start")
async def start_onboarding():
    return {"onboarding_id": "test_onboarding_123", "status": "started"}

# Integration endpoints
@app.get("/api/v1/platforms/google_ads/status")
async def google_ads_status():
    return {"status": "connected", "last_sync": "2025-09-03T14:00:00Z"}

@app.get("/api/v1/platforms/facebook_ads/status")
async def facebook_ads_status():
    return {"status": "connected", "last_sync": "2025-09-03T14:00:00Z"}

@app.get("/api/v1/platforms/linkedin_ads/status")
async def linkedin_ads_status():
    return {"status": "connected", "last_sync": "2025-09-03T14:00:00Z"}

@app.get("/api/v1/platforms/youtube_ads/status")
async def youtube_ads_status():
    return {"status": "connected", "last_sync": "2025-09-03T14:00:00Z"}

@app.post("/api/v1/webhooks")
async def create_webhook():
    return {"webhook_id": "test_webhook_123", "status": "registered"}

@app.get("/api/v1/integrations/email/status")
async def email_integration_status():
    return {"status": "connected", "provider": "sendgrid"}

@app.get("/api/v1/integrations/analytics/status")
async def analytics_integration_status():
    return {"status": "connected", "provider": "google_analytics"}

# Legal compliance endpoints
@app.post("/api/v1/legal/advertising/compliance")
async def advertising_compliance():
    return {"compliant": True, "jurisdiction": "california", "issues": []}

@app.post("/api/v1/legal/cases")
async def create_case():
    return {"case_id": "test_case_123", "status": "created"}

@app.get("/api/v1/legal/conflicts/check")
async def professional_liability_check():
    return {"conflict_found": False, "status": "clear"}

@app.post("/api/v1/legal/hipaa/validate")
async def hipaa_validation():
    return {"compliant": True, "encryption": "AES-256", "status": "validated"}

@app.post("/api/v1/legal/ethical-walls")
async def ethical_walls():
    return {"wall_enforced": True, "status": "protected"}

if __name__ == "__main__":
    uvicorn.run("minimal_test_server:app", host="0.0.0.0", port=8000, reload=True)