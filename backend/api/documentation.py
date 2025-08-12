"""
API Documentation Endpoints
Provides documentation, SDKs, and developer resources
"""

from fastapi import APIRouter, Response, Request, Depends, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse, PlainTextResponse
from typing import Dict, Any, Optional
import json
from pydantic import BaseModel

from ..core.openapi import (
    OpenAPIConfig,
    generate_postman_collection,
    generate_api_client_sdk
)
from ..auth import get_current_user
from ..models import User

router = APIRouter(prefix="/api/docs", tags=["documentation"])


class SDKGenerationRequest(BaseModel):
    """Request for SDK generation."""
    language: str  # python, javascript, typescript
    include_examples: bool = True
    include_types: bool = True


class WebhookSubscriptionRequest(BaseModel):
    """Request for webhook subscription."""
    event_type: str
    endpoint_url: str
    secret: Optional[str] = None
    active: bool = True


@router.get("/", response_class=HTMLResponse)
async def get_documentation_portal(request: Request):
    """
    Get interactive API documentation portal.
    
    Provides comprehensive documentation with examples and guides.
    """
    html_content = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>HODOS Marketing API Documentation</title>
        <meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
        <link href="https://cdnjs.cloudflare.com/ajax/libs/prism/1.24.1/themes/prism-tomorrow.min.css" rel="stylesheet">
        <style>
            body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; }
            .hero { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 60px 0; }
            .code-block { background: #2d2d2d; color: #f8f8f2; padding: 20px; border-radius: 8px; margin: 20px 0; }
            .feature-card { border: none; box-shadow: 0 4px 6px rgba(0,0,0,0.1); transition: transform 0.2s; }
            .feature-card:hover { transform: translateY(-5px); }
            .endpoint-badge { display: inline-block; padding: 4px 12px; border-radius: 4px; font-size: 12px; font-weight: 600; }
            .get { background: #61affe; color: white; }
            .post { background: #49cc90; color: white; }
            .put { background: #fca130; color: white; }
            .delete { background: #f93e3e; color: white; }
        </style>
    </head>
    <body>
        <div class="hero">
            <div class="container">
                <h1 class="display-4 fw-bold">HODOS Marketing API</h1>
                <p class="lead">AI-Powered Marketing Automation Platform</p>
                <div class="mt-4">
                    <a href="/docs" class="btn btn-light btn-lg me-3">Interactive Docs</a>
                    <a href="/redoc" class="btn btn-outline-light btn-lg">API Reference</a>
                </div>
            </div>
        </div>
        
        <div class="container my-5">
            <div class="row">
                <div class="col-md-8">
                    <h2 class="mb-4">Quick Start</h2>
                    
                    <div class="card feature-card mb-4">
                        <div class="card-body">
                            <h5>1. Authentication</h5>
                            <p>Get your API token by logging in:</p>
                            <pre class="code-block"><code class="language-bash">curl -X POST https://api.hodosmarketing.com/api/v1/auth/login \\
  -H "Content-Type: application/json" \\
  -d '{"email": "your@email.com", "password": "your_password"}'</code></pre>
                        </div>
                    </div>
                    
                    <div class="card feature-card mb-4">
                        <div class="card-body">
                            <h5>2. Create a Campaign</h5>
                            <p>Launch your first multi-channel campaign:</p>
                            <pre class="code-block"><code class="language-python">import requests

headers = {"Authorization": "Bearer YOUR_TOKEN"}
campaign = {
    "name": "Summer Sale 2024",
    "type": "multi_channel",
    "channels": ["google_ads", "facebook", "email"],
    "budget": 10000,
    "target_audience": {
        "age_range": [25, 45],
        "interests": ["shopping", "fashion"]
    }
}

response = requests.post(
    "https://api.hodosmarketing.com/api/v1/campaigns",
    json=campaign,
    headers=headers
)
print(response.json())</code></pre>
                        </div>
                    </div>
                    
                    <div class="card feature-card mb-4">
                        <div class="card-body">
                            <h5>3. Get ML Predictions</h5>
                            <p>Use AI to predict customer behavior:</p>
                            <pre class="code-block"><code class="language-javascript">const response = await fetch('/api/v1/ml/predict/conversion', {
    method: 'POST',
    headers: {
        'Authorization': 'Bearer YOUR_TOKEN',
        'Content-Type': 'application/json'
    },
    body: JSON.stringify({
        customer_id: 123,
        campaign_data: {
            channel: 'email',
            budget: 1000
        }
    })
});

const prediction = await response.json();
console.log(`Conversion probability: ${prediction.conversion_probability}`);</code></pre>
                        </div>
                    </div>
                    
                    <h2 class="mb-4 mt-5">Core Features</h2>
                    
                    <div class="row">
                        <div class="col-md-6 mb-3">
                            <div class="card feature-card h-100">
                                <div class="card-body">
                                    <h5>🤖 AI-Powered Agents</h5>
                                    <p>CrewAI agents for content generation, optimization, and automation across all marketing channels.</p>
                                </div>
                            </div>
                        </div>
                        <div class="col-md-6 mb-3">
                            <div class="card feature-card h-100">
                                <div class="card-body">
                                    <h5>📊 Predictive Analytics</h5>
                                    <p>ML models for conversion, CTR, LTV, and churn prediction with real-time insights.</p>
                                </div>
                            </div>
                        </div>
                        <div class="col-md-6 mb-3">
                            <div class="card feature-card h-100">
                                <div class="card-body">
                                    <h5>🎯 Multi-Channel Support</h5>
                                    <p>Integrate with 15+ platforms including Google, Facebook, LinkedIn, TikTok, and more.</p>
                                </div>
                            </div>
                        </div>
                        <div class="col-md-6 mb-3">
                            <div class="card feature-card h-100">
                                <div class="card-body">
                                    <h5>⚡ Real-time Optimization</h5>
                                    <p>Automatic budget allocation and campaign optimization based on performance data.</p>
                                </div>
                            </div>
                        </div>
                    </div>
                    
                    <h2 class="mb-4 mt-5">Popular Endpoints</h2>
                    
                    <div class="list-group">
                        <div class="list-group-item">
                            <div class="d-flex align-items-center">
                                <span class="endpoint-badge post me-3">POST</span>
                                <div>
                                    <h6 class="mb-1">/api/v1/campaigns</h6>
                                    <small class="text-muted">Create a new marketing campaign</small>
                                </div>
                            </div>
                        </div>
                        <div class="list-group-item">
                            <div class="d-flex align-items-center">
                                <span class="endpoint-badge get me-3">GET</span>
                                <div>
                                    <h6 class="mb-1">/api/v1/analytics/dashboard</h6>
                                    <small class="text-muted">Get comprehensive analytics dashboard</small>
                                </div>
                            </div>
                        </div>
                        <div class="list-group-item">
                            <div class="d-flex align-items-center">
                                <span class="endpoint-badge post me-3">POST</span>
                                <div>
                                    <h6 class="mb-1">/api/v1/ml/predict/conversion</h6>
                                    <small class="text-muted">Predict customer conversion probability</small>
                                </div>
                            </div>
                        </div>
                        <div class="list-group-item">
                            <div class="d-flex align-items-center">
                                <span class="endpoint-badge post me-3">POST</span>
                                <div>
                                    <h6 class="mb-1">/api/v1/ai/generate/content</h6>
                                    <small class="text-muted">Generate AI-powered marketing content</small>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
                
                <div class="col-md-4">
                    <h3>Resources</h3>
                    <div class="list-group mb-4">
                        <a href="/api/docs/openapi.json" class="list-group-item list-group-item-action">
                            📄 OpenAPI Specification
                        </a>
                        <a href="/api/docs/postman" class="list-group-item list-group-item-action">
                            📮 Postman Collection
                        </a>
                        <a href="/api/docs/sdk/python" class="list-group-item list-group-item-action">
                            🐍 Python SDK
                        </a>
                        <a href="/api/docs/sdk/javascript" class="list-group-item list-group-item-action">
                            📜 JavaScript SDK
                        </a>
                        <a href="/api/docs/sdk/typescript" class="list-group-item list-group-item-action">
                            📘 TypeScript SDK
                        </a>
                    </div>
                    
                    <h3>Rate Limits</h3>
                    <div class="card mb-4">
                        <div class="card-body">
                            <p class="small mb-2"><strong>Standard:</strong> 100 requests/minute</p>
                            <p class="small mb-2"><strong>Pro:</strong> 500 requests/minute</p>
                            <p class="small mb-0"><strong>Enterprise:</strong> Unlimited</p>
                        </div>
                    </div>
                    
                    <h3>Status</h3>
                    <div class="card">
                        <div class="card-body">
                            <p class="small mb-2">🟢 API: Operational</p>
                            <p class="small mb-2">🟢 ML Models: Operational</p>
                            <p class="small mb-0">🟢 Webhooks: Operational</p>
                        </div>
                    </div>
                </div>
            </div>
        </div>
        
        <script src="https://cdnjs.cloudflare.com/ajax/libs/prism/1.24.1/prism.min.js"></script>
        <script src="https://cdnjs.cloudflare.com/ajax/libs/prism/1.24.1/components/prism-bash.min.js"></script>
        <script src="https://cdnjs.cloudflare.com/ajax/libs/prism/1.24.1/components/prism-python.min.js"></script>
        <script src="https://cdnjs.cloudflare.com/ajax/libs/prism/1.24.1/components/prism-javascript.min.js"></script>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)


@router.get("/openapi.json", response_class=JSONResponse)
async def get_openapi_schema(request: Request):
    """
    Get OpenAPI 3.0 specification.
    
    Returns the complete OpenAPI schema for the API.
    """
    return JSONResponse(
        content=OpenAPIConfig.custom_openapi(request.app),
        media_type="application/json"
    )


@router.get("/postman", response_class=JSONResponse)
async def get_postman_collection(request: Request):
    """
    Get Postman collection.
    
    Returns a Postman collection for easy API testing.
    """
    collection = generate_postman_collection(request.app)
    return JSONResponse(
        content=collection,
        media_type="application/json",
        headers={
            "Content-Disposition": "attachment; filename=hodos-marketing-api.postman_collection.json"
        }
    )


@router.get("/sdk/{language}", response_class=PlainTextResponse)
async def get_sdk(request: Request, language: str):
    """
    Get API client SDK.
    
    Generate SDK for specified programming language.
    Supported languages: python, javascript, typescript
    """
    try:
        sdk_code = generate_api_client_sdk(request.app, language)
        
        # Set appropriate file extension
        extensions = {
            "python": "py",
            "javascript": "js",
            "typescript": "ts"
        }
        ext = extensions.get(language, "txt")
        
        return PlainTextResponse(
            content=sdk_code,
            media_type="text/plain",
            headers={
                "Content-Disposition": f"attachment; filename=hodos-client.{ext}"
            }
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/sdk/generate")
async def generate_custom_sdk(
    request: Request,
    sdk_request: SDKGenerationRequest,
    current_user: User = Depends(get_current_user)
):
    """
    Generate custom SDK with specific options.
    
    Allows customization of SDK generation with examples and types.
    """
    try:
        # Generate SDK with custom options
        sdk_code = generate_api_client_sdk(request.app, sdk_request.language)
        
        # TODO: Apply customization options (examples, types, etc.)
        
        return {
            "status": "success",
            "language": sdk_request.language,
            "sdk": sdk_code,
            "options": sdk_request.dict()
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/webhooks/events")
async def get_webhook_events():
    """
    List available webhook events.
    
    Returns all webhook events that can be subscribed to.
    """
    events = [
        {
            "event": "campaign.created",
            "description": "Triggered when a new campaign is created",
            "payload": {
                "campaign_id": "integer",
                "name": "string",
                "type": "string",
                "channels": "array"
            }
        },
        {
            "event": "campaign.status_changed",
            "description": "Triggered when campaign status changes",
            "payload": {
                "campaign_id": "integer",
                "old_status": "string",
                "new_status": "string",
                "reason": "string"
            }
        },
        {
            "event": "conversion.tracked",
            "description": "Triggered when a conversion is tracked",
            "payload": {
                "campaign_id": "integer",
                "customer_id": "integer",
                "conversion_type": "string",
                "value": "number"
            }
        },
        {
            "event": "budget.depleted",
            "description": "Triggered when campaign budget is depleted",
            "payload": {
                "campaign_id": "integer",
                "remaining_budget": "number",
                "daily_spend": "number"
            }
        },
        {
            "event": "ml.prediction",
            "description": "Triggered for ML prediction events",
            "payload": {
                "prediction_type": "string",
                "customer_id": "integer",
                "result": "object"
            }
        }
    ]
    
    return {"events": events}


@router.post("/webhooks/subscribe")
async def subscribe_webhook(
    webhook_request: WebhookSubscriptionRequest,
    current_user: User = Depends(get_current_user)
):
    """
    Subscribe to webhook events.
    
    Register an endpoint to receive webhook notifications.
    """
    # TODO: Implement webhook subscription logic
    # This would typically store the subscription in database
    
    return {
        "status": "success",
        "subscription_id": "sub_123456",
        "event_type": webhook_request.event_type,
        "endpoint_url": webhook_request.endpoint_url,
        "active": webhook_request.active
    }


@router.get("/examples/{endpoint_group}")
async def get_api_examples(endpoint_group: str):
    """
    Get code examples for specific endpoint group.
    
    Returns practical examples in multiple languages.
    """
    examples = {
        "campaigns": {
            "description": "Campaign management examples",
            "examples": [
                {
                    "title": "Create Multi-Channel Campaign",
                    "languages": {
                        "curl": """curl -X POST https://api.hodosmarketing.com/api/v1/campaigns \\
  -H "Authorization: Bearer YOUR_TOKEN" \\
  -H "Content-Type: application/json" \\
  -d '{
    "name": "Summer Sale 2024",
    "type": "multi_channel",
    "channels": ["google_ads", "facebook", "email"],
    "budget": 10000,
    "start_date": "2024-06-01",
    "end_date": "2024-08-31"
  }'""",
                        "python": """import requests

client = HODOSClient(api_key="YOUR_TOKEN")
campaign = client.create_campaign({
    "name": "Summer Sale 2024",
    "type": "multi_channel",
    "channels": ["google_ads", "facebook", "email"],
    "budget": 10000,
    "start_date": "2024-06-01",
    "end_date": "2024-08-31"
})
print(f"Created campaign: {campaign['id']}")""",
                        "javascript": """const client = new HODOSClient('YOUR_TOKEN');

const campaign = await client.createCampaign({
    name: 'Summer Sale 2024',
    type: 'multi_channel',
    channels: ['google_ads', 'facebook', 'email'],
    budget: 10000,
    start_date: '2024-06-01',
    end_date: '2024-08-31'
});

console.log(`Created campaign: ${campaign.id}`);"""
                    }
                }
            ]
        },
        "ml": {
            "description": "Machine learning prediction examples",
            "examples": [
                {
                    "title": "Get Customer Insights",
                    "languages": {
                        "python": """# Get comprehensive ML insights for a customer
insights = client.get_customer_insights(customer_id=123)

print(f"Conversion probability: {insights['ml_scores']['conversion_probability']}")
print(f"Predicted LTV: ${insights['ml_scores']['predicted_ltv']}")
print(f"Churn risk: {insights['ml_scores']['churn_probability']}")

# Take action based on insights
if insights['ml_scores']['churn_probability'] > 0.7:
    # High churn risk - launch retention campaign
    retention_campaign = client.create_campaign({
        "name": f"Retention - Customer {customer_id}",
        "type": "retention",
        "channels": ["email", "sms"],
        "target_customers": [customer_id]
    })"""
                    }
                }
            ]
        }
    }
    
    if endpoint_group not in examples:
        raise HTTPException(status_code=404, detail="Example group not found")
    
    return examples[endpoint_group]


@router.get("/changelog")
async def get_api_changelog():
    """
    Get API changelog.
    
    Returns version history and changes.
    """
    changelog = [
        {
            "version": "1.0.0",
            "date": "2024-01-15",
            "changes": [
                "Initial release with core features",
                "Multi-channel campaign support",
                "AI content generation with CrewAI",
                "ML predictions for conversion, CTR, LTV, and churn",
                "15+ platform integrations"
            ]
        },
        {
            "version": "0.9.0",
            "date": "2023-12-01",
            "changes": [
                "Beta release",
                "Added YouTube Ads integration",
                "Implemented reinforcement learning budget optimizer",
                "Enhanced email marketing capabilities"
            ]
        }
    ]
    
    return {"changelog": changelog}


@router.get("/migration-guide")
async def get_migration_guide():
    """
    Get migration guide from other platforms.
    
    Provides guides for migrating from popular marketing platforms.
    """
    guides = {
        "hubspot": {
            "title": "Migrating from HubSpot",
            "steps": [
                "Export contacts and companies from HubSpot",
                "Use our import API to bulk upload customers",
                "Map HubSpot workflows to HODOS campaigns",
                "Configure webhook forwarding for real-time sync"
            ],
            "estimated_time": "2-4 hours",
            "automation_available": True
        },
        "salesforce": {
            "title": "Migrating from Salesforce Marketing Cloud",
            "steps": [
                "Export subscriber lists and journey data",
                "Import customer data using our CDP endpoints",
                "Recreate journeys as HODOS automation workflows",
                "Set up bi-directional sync with Salesforce CRM"
            ],
            "estimated_time": "4-8 hours",
            "automation_available": True
        },
        "mailchimp": {
            "title": "Migrating from Mailchimp",
            "steps": [
                "Export audience and campaign data",
                "Import contacts with tags and segments",
                "Recreate email templates in visual builder",
                "Set up automation workflows"
            ],
            "estimated_time": "1-2 hours",
            "automation_available": True
        }
    }
    
    return {"migration_guides": guides}