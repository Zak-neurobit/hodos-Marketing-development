# HODOS Marketing Platform - API Documentation

<div align="center">
  <img src="assets/logos/hodos-logo-transparent.png" alt="HODOS Marketing API" width="200"/>
  
  # Complete API Reference
  ### Version 1.0 | Last Updated: January 2025
</div>

## 📋 Table of Contents

- [Overview](#overview)
- [Authentication](#authentication)
- [Base URL](#base-url)
- [Rate Limiting](#rate-limiting)
- [Error Handling](#error-handling)
- [API Endpoints](#api-endpoints)
  - [Core Features](#core-features)
  - [AI & Content Generation](#ai--content-generation)
  - [Analytics & Reporting](#analytics--reporting)
  - [Platform Integrations](#platform-integrations)
  - [Marketing Features](#marketing-features)
  - [Optimization & Intelligence](#optimization--intelligence)
  - [Machine Learning](#machine-learning)
  - [Security & Compliance](#security--compliance)
  - [Business Features](#business-features)
  - [Infrastructure & Support](#infrastructure--support)
- [WebSocket APIs](#websocket-apis)
- [Webhooks](#webhooks)
- [SDKs & Libraries](#sdks--libraries)
- [Code Examples](#code-examples)

## 🚀 Overview

The HODOS Marketing Platform API provides programmatic access to all platform features including:

- **47 AI Agents** for autonomous marketing optimization
- **Platform Integrations** with Facebook, Google, TikTok, LinkedIn, YouTube, and more
- **AI Content Generation** using GPT-4 Turbo and DALL-E 3
- **Real-time Analytics** and performance tracking
- **Advanced ML Models** for predictions and optimization
- **Enterprise Security** with JWT authentication and rate limiting

### API Statistics
- **Total Routers**: 57
- **Total Endpoints**: 800+
- **WebSocket Connections**: 5 different types
- **Supported Platforms**: 15+ marketing platforms
- **AI Models**: GPT-4 Turbo, DALL-E 3, Custom ML models

## 🔐 Authentication

The API uses JWT (JSON Web Token) authentication with refresh tokens.

### Obtaining Access Token

```http
POST /api/v1/auth/token
Content-Type: application/x-www-form-urlencoded

username=user@example.com&password=yourpassword
```

**Response:**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer",
  "expires_in": 1800
}
```

### Using Access Token

Include the token in the Authorization header:

```http
GET /api/v1/campaigns
Authorization: Bearer eyJhbGciOiJIUzI1NiIs...
```

### Refreshing Token

```http
POST /api/v1/auth/refresh
Content-Type: application/json

{
  "refresh_token": "eyJhbGciOiJIUzI1NiIs..."
}
```

### API Key Authentication

For server-to-server integration:

```http
GET /api/v1/campaigns
X-API-Key: hodos_live_sk_1234567890abcdef
```

## 🌐 Base URL

```
Production: https://api.hodos.marketing
Staging: https://staging-api.hodos.marketing
Local Development: http://localhost:8000
```

## ⚡ Rate Limiting

Rate limits vary by subscription tier:

| Tier | Requests/Min | Requests/Hour | AI Requests/Hour |
|------|--------------|---------------|------------------|
| Free | 60 | 1,000 | 10 |
| Starter | 300 | 10,000 | 100 |
| Professional | 1,000 | 50,000 | 500 |
| Enterprise | Custom | Custom | Custom |

**Rate Limit Headers:**
```http
X-RateLimit-Limit: 1000
X-RateLimit-Remaining: 999
X-RateLimit-Reset: 1640995200
```

## ❌ Error Handling

All errors follow a consistent format:

```json
{
  "detail": {
    "code": "VALIDATION_ERROR",
    "message": "Invalid campaign configuration",
    "field": "budget",
    "request_id": "req_1234567890"
  }
}
```

**Common Error Codes:**
- `400` - Bad Request
- `401` - Unauthorized
- `403` - Forbidden
- `404` - Not Found
- `429` - Rate Limited
- `500` - Internal Server Error

## 📚 API Endpoints

### Core Features

#### Authentication & Authorization

##### Basic Authentication
```http
POST /api/v1/auth/register
POST /api/v1/auth/token
GET  /api/v1/auth/me
```

##### Enhanced Authentication
```http
# Session Management
GET    /api/v1/auth-enhanced/sessions
DELETE /api/v1/auth-enhanced/sessions/{session_id}
POST   /api/v1/auth-enhanced/sessions/revoke-all

# Two-Factor Authentication
POST   /api/v1/auth-enhanced/2fa/enable
POST   /api/v1/auth-enhanced/2fa/verify-setup
POST   /api/v1/auth-enhanced/2fa/disable
GET    /api/v1/auth-enhanced/2fa/backup-codes

# Password Management
POST   /api/v1/auth-enhanced/password/reset
POST   /api/v1/auth-enhanced/password/reset/complete

# API Keys
GET    /api/v1/auth-enhanced/workspaces/{workspace_id}/api-keys
POST   /api/v1/auth-enhanced/workspaces/{workspace_id}/api-keys
DELETE /api/v1/auth-enhanced/workspaces/{workspace_id}/api-keys/{key_id}
```

##### Multi-Factor Authentication
```http
GET    /api/v1/mfa/methods
POST   /api/v1/mfa/setup/{method}
POST   /api/v1/mfa/verify
POST   /api/v1/mfa/backup-codes/regenerate
DELETE /api/v1/mfa/disable/{method}
```

#### Workspace Management
```http
GET    /api/v1/workspaces
POST   /api/v1/workspaces
GET    /api/v1/workspaces/{workspace_id}
GET    /api/v1/workspaces/{workspace_id}/members
```

**Example: Create Workspace**
```bash
curl -X POST https://api.hodos.marketing/api/v1/workspaces \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "My Agency",
    "industry": "marketing_agency",
    "timezone": "America/New_York"
  }'
```

#### Campaign Management
```http
GET    /api/v1/campaigns
POST   /api/v1/campaigns
GET    /api/v1/campaigns/{campaign_id}
PATCH  /api/v1/campaigns/{campaign_id}
```

**Example: Create Multi-Platform Campaign**
```bash
curl -X POST https://api.hodos.marketing/api/v1/campaigns \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Summer Sale 2025",
    "platforms": ["facebook", "google", "tiktok"],
    "budget": 10000,
    "start_date": "2025-06-01",
    "end_date": "2025-08-31",
    "objective": "conversions",
    "targeting": {
      "age_min": 25,
      "age_max": 54,
      "interests": ["fashion", "shopping"],
      "locations": ["US"]
    }
  }'
```

### AI & Content Generation

#### AI Content Generation v2
```http
POST /api/v2/ai/generate/ad-copy
POST /api/v2/ai/generate/email
POST /api/v2/ai/generate/image
POST /api/v2/ai/generate/social-posts
POST /api/v2/ai/generate/meme
POST /api/v2/ai/optimize/copy
POST /api/v2/ai/image/add-text
POST /api/v2/ai/image/optimize-platform
```

**Example: Generate Ad Copy with GPT-4**
```bash
curl -X POST https://api.hodos.marketing/api/v2/ai/generate/ad-copy \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Summer fashion collection for young professionals",
    "platform": "facebook",
    "tone": "professional",
    "include_cta": true,
    "variations": 3,
    "brand_voice": {
      "personality": "modern, sophisticated",
      "values": ["quality", "sustainability"]
    }
  }'
```

**Example: Generate Image with DALL-E 3**
```bash
curl -X POST https://api.hodos.marketing/api/v2/ai/generate/image \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Modern office space with professionals using laptops",
    "size": "1024x1024",
    "style": "photographic",
    "brand_colors": ["#1E40AF", "#FFFFFF"],
    "platform": "instagram"
  }'
```

#### AI Agents
```http
POST /api/v1/agents/generate-optimization-plan
POST /api/v1/agents/monitor-campaigns
```

#### AI Advanced Features
```http
POST /api/v1/ai-advanced/predict/performance
POST /api/v1/ai-advanced/optimize/budget
POST /api/v1/ai-advanced/detect/anomalies
GET  /api/v1/ai-advanced/insights/{workspace_id}
POST /api/v1/ai-advanced/creative/generate-batch
POST /api/v1/ai-advanced/creative/ab-test
```

### Analytics & Reporting

#### Real-time Analytics
```http
GET  /api/v1/analytics/dashboard/{workspace_id}
GET  /api/v1/analytics/campaigns/{campaign_id}/performance
POST /api/v2/analytics/metrics/realtime
GET  /api/v2/analytics/performance/score
```

**Example: Get Real-time Metrics**
```bash
curl -X POST https://api.hodos.marketing/api/v2/analytics/metrics/realtime \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{
    "workspace_id": "ws_123",
    "metrics": ["impressions", "clicks", "conversions", "spend"],
    "platforms": ["facebook", "google"],
    "time_range": "last_hour"
  }'
```

#### Custom Reports
```http
POST /api/v2/analytics/reports/generate
GET  /api/v2/analytics/reports/types
POST /api/v1/reporting/schedule
GET  /api/v1/reporting/templates
```

### Platform Integrations

#### Facebook/Meta Ads
```http
POST /api/v1/platforms/connect
```

**Example: Connect Facebook Account**
```bash
curl -X POST https://api.hodos.marketing/api/v1/platforms/connect \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{
    "platform": "facebook",
    "access_token": "EAABsbCS...",
    "ad_account_id": "act_123456789"
  }'
```

#### Google Ads
```http
POST /api/v1/platforms/campaigns/create
```

**Example: Create Google Search Campaign**
```bash
curl -X POST https://api.hodos.marketing/api/v1/platforms/campaigns/create \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{
    "platform": "google",
    "campaign_type": "search",
    "name": "Brand Keywords Campaign",
    "budget_daily": 100,
    "keywords": [
      {"text": "marketing platform", "match_type": "exact"},
      {"text": "ai marketing", "match_type": "phrase"}
    ],
    "ad_groups": [{
      "name": "Core Keywords",
      "ads": [{
        "headlines": ["AI Marketing Platform", "Automate Your Marketing", "47 AI Agents Working 24/7"],
        "descriptions": ["Revolutionary platform with AI agents", "Get started with 14-day free trial"]
      }]
    }]
  }'
```

#### GoHighLevel CRM
```http
# Campaign Management
POST /api/v1/ghl/campaigns
GET  /api/v1/ghl/campaigns
POST /api/v1/ghl/campaigns/{campaign_id}/send

# Contact Management
POST /api/v1/ghl/contacts/sync
GET  /api/v1/ghl/contacts
POST /api/v1/ghl/messages/send

# Workflow Automation
POST /api/v1/ghl/workflows
POST /api/v1/ghl/workflows/design
POST /api/v1/ghl/workflows/trigger

# AI-Powered Features
POST /api/v1/ghl/ai/optimize-pipeline
POST /api/v1/ghl/ai/customer-journey
POST /api/v1/ghl/ai/nurture-sequence
```

#### YouTube Ads
```http
POST /api/v1/youtube/campaigns
POST /api/v1/youtube/videos/upload
POST /api/v1/youtube/ai/generate-video-script
GET  /api/v1/youtube/best-practices/{video_type}
```

#### TikTok Ads
```http
POST /api/v1/tiktok/auth/url
POST /api/v1/tiktok/campaigns
GET  /api/v1/tiktok/targeting/interests
GET  /api/v1/tiktok/insights/audience
```

#### LinkedIn Ads
```http
POST /api/v1/linkedin/campaigns
POST /api/v1/linkedin/campaign-groups
GET  /api/v1/linkedin/targeting/facets/{facet_type}
POST /api/v1/linkedin/audience-insights
```

### Marketing Features

#### Email Marketing
```http
POST /api/v1/email/campaigns
POST /api/v1/email/campaigns/generate
POST /api/v1/email/campaigns/{campaign_id}/ab-test
POST /api/v1/email/templates/visual-builder
POST /api/v1/email/subject-lines/generate
```

**Example: AI-Generated Email Campaign**
```bash
curl -X POST https://api.hodos.marketing/api/v1/email/campaigns/generate \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{
    "campaign_type": "welcome_series",
    "brand_info": {
      "name": "TechStart",
      "industry": "saas",
      "tone": "friendly_professional"
    },
    "num_emails": 5,
    "days_between": 3,
    "goals": ["education", "conversion"],
    "personalization_fields": ["first_name", "company", "role"]
  }'
```

#### Landing Pages
```http
POST /api/v1/landing-pages/generate
POST /api/v1/landing-pages/pages
POST /api/v1/landing-pages/pages/{page_id}/ab-test
POST /api/v1/landing-pages/pages/{page_id}/optimize
```

#### Marketing Automation
```http
POST /api/v1/marketing-automation/workflows
POST /api/v1/marketing-automation/workflows/{workflow_id}/enroll
GET  /api/v1/marketing-automation/workflows/{workflow_id}/analytics
```

### Optimization & Intelligence

#### Campaign Optimization
```http
POST /api/v1/optimization/analyze
POST /api/v1/optimization/optimize-budget
POST /api/v1/optimization/ab-test/create
POST /api/v1/optimization/ab-test/analyze
```

#### Attribution
```http
POST /api/v1/attribution/models
POST /api/v1/attribution/analyze
GET  /api/v1/attribution/reports/{workspace_id}
GET  /api/v1/attribution/touchpoints/{customer_id}
```

#### Competitor Analysis
```http
POST /api/v1/competitor-analysis/competitors
POST /api/v1/competitor-analysis/competitors/{competitor_id}/analyze
POST /api/v1/competitor-analysis/competitors/{competitor_id}/detect-campaigns
GET  /api/v1/competitor-analysis/insights
```

### Machine Learning

#### ML Predictions
```http
POST /api/v1/ml/predict/conversion
POST /api/v1/ml/predict/churn
POST /api/v1/ml/predict/ltv
POST /api/v1/ml/predict/ctr
POST /api/v1/ml/optimize/budget
```

**Example: Predict Customer Lifetime Value**
```bash
curl -X POST https://api.hodos.marketing/api/v1/ml/predict/ltv \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{
    "customer_data": {
      "acquisition_channel": "facebook",
      "first_purchase_value": 49.99,
      "category_purchased": "electronics",
      "engagement_score": 0.75
    }
  }'
```

#### ML Model Management
```http
POST /api/v1/ml/models/train
GET  /api/v1/ml/models/status
GET  /api/v1/ml/monitoring/drift
POST /api/v1/ml-monitoring/retrain/{model_name}
```

### Security & Compliance

#### Security
```http
GET  /api/v1/security/audit-logs
POST /api/v1/security/encrypt
POST /api/v1/security/compliance-check
GET  /api/v1/security/reports/soc2
```

#### GDPR Compliance
```http
POST /api/v1/gdpr/request/{request_type}
POST /api/v1/gdpr/consent
POST /api/v1/gdpr/consent/withdraw
GET  /api/v1/gdpr/privacy-dashboard
```

#### Fraud Detection
```http
POST /api/v1/fraud-detection/detect
GET  /api/v1/fraud-detection/alerts
POST /api/v1/fraud-detection/block-source
GET  /api/v1/fraud-detection/risk-assessment/{campaign_id}
```

### Business Features

#### Billing & Subscriptions
```http
GET  /api/v1/billing/plans
POST /api/v1/billing/subscriptions/create
GET  /api/v1/billing/invoices/{workspace_id}
POST /api/v1/billing/usage/record
```

#### White Label
```http
POST /api/v1/white-label/agencies/create
PUT  /api/v1/white-label/agencies/{agency_id}/branding
POST /api/v1/white-label/agencies/{agency_id}/clients
GET  /api/v1/white-label/portal/{client_id}
```

**Example: Create White Label Agency**
```bash
curl -X POST https://api.hodos.marketing/api/v1/white-label/agencies/create \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Premium Marketing Solutions",
    "domain": "marketing.premiumsolutions.com",
    "branding": {
      "logo_url": "https://...",
      "primary_color": "#1E40AF",
      "support_email": "support@premiumsolutions.com"
    }
  }'
```

#### Marketplace
```http
POST /api/v1/marketplace/items
GET  /api/v1/marketplace/items/search
POST /api/v1/marketplace/items/{item_id}/purchase
POST /api/v1/marketplace/seller/register
```

## 🔌 WebSocket APIs

### Main WebSocket Connection
```javascript
const ws = new WebSocket('wss://api.hodos.marketing/api/v1/ws');

ws.onopen = () => {
  // Authenticate
  ws.send(JSON.stringify({
    type: 'auth',
    token: 'your-jwt-token'
  }));
  
  // Subscribe to campaign updates
  ws.send(JSON.stringify({
    type: 'subscribe',
    channel: 'campaign_updates',
    campaign_id: 'camp_123'
  }));
};

ws.onmessage = (event) => {
  const data = JSON.parse(event.data);
  console.log('Received:', data);
};
```

### Available WebSocket Endpoints

1. **Main Connection**: `/api/v1/ws`
2. **Analytics Stream**: `/api/v1/ws/analytics/{workspace_id}`
3. **Campaign Metrics**: `/api/v1/ws/analytics/campaign/{campaign_id}`
4. **Voice Commands**: `/api/v1/voice-commands/stream/{session_id}`
5. **AR/VR Preview**: `/api/v1/ar-vr-preview/ws/preview/{session_id}`
6. **Transparency Updates**: `/api/v1/transparency/ws/{workspace_id}`

### WebSocket Message Types

```javascript
// Campaign Update
{
  "type": "campaign_update",
  "campaign_id": "camp_123",
  "metrics": {
    "impressions": 15234,
    "clicks": 523,
    "conversions": 47,
    "spend": 234.56
  },
  "timestamp": "2025-01-15T10:30:00Z"
}

// AI Agent Status
{
  "type": "agent_status",
  "agent": "budget_optimizer",
  "status": "optimizing",
  "message": "Reallocating budget across campaigns",
  "progress": 0.75
}

// Real-time Alert
{
  "type": "alert",
  "severity": "warning",
  "title": "Unusual spend pattern detected",
  "campaign_id": "camp_456",
  "action_required": true
}
```

## 🪝 Webhooks

### Setting Up Webhooks

```bash
curl -X POST https://api.hodos.marketing/api/v1/webhooks/subscriptions \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://your-domain.com/webhooks/hodos",
    "events": [
      "campaign.created",
      "campaign.updated",
      "conversion.tracked",
      "budget.exceeded",
      "ai.content_generated"
    ],
    "secret": "your-webhook-secret"
  }'
```

### Webhook Event Types

- **Campaign Events**: `campaign.created`, `campaign.updated`, `campaign.paused`, `campaign.completed`
- **Performance Events**: `conversion.tracked`, `milestone.reached`, `performance.anomaly`
- **Budget Events**: `budget.exceeded`, `budget.depleted`, `budget.reallocated`
- **AI Events**: `ai.content_generated`, `ai.optimization_complete`, `ai.prediction_ready`
- **Platform Events**: `platform.connected`, `platform.disconnected`, `platform.error`
- **Alert Events**: `alert.triggered`, `alert.resolved`

### Webhook Payload Example

```json
{
  "id": "evt_1234567890",
  "type": "conversion.tracked",
  "created": 1704067200,
  "data": {
    "campaign_id": "camp_123",
    "platform": "facebook",
    "conversion_value": 49.99,
    "attribution": {
      "first_touch": "facebook_ad_123",
      "last_touch": "email_campaign_456",
      "touchpoints": 5
    }
  }
}
```

### Verifying Webhook Signatures

```python
import hmac
import hashlib

def verify_webhook(payload, signature, secret):
    expected = hmac.new(
        secret.encode('utf-8'),
        payload.encode('utf-8'),
        hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(expected, signature)
```

## 📱 SDKs & Libraries

### Official SDKs

- **Python**: `pip install hodos-marketing`
- **Node.js**: `npm install @hodos/marketing-sdk`
- **PHP**: `composer require hodos/marketing-sdk`
- **Ruby**: `gem install hodos-marketing`
- **Go**: `go get github.com/hodos/marketing-sdk-go`

### Python SDK Example

```python
from hodos import HodosClient

# Initialize client
client = HodosClient(api_key="your-api-key")

# Create campaign
campaign = client.campaigns.create(
    name="Summer Sale 2025",
    platforms=["facebook", "google"],
    budget=10000,
    objective="conversions"
)

# Generate ad copy with AI
ad_copy = client.ai.generate_ad_copy(
    prompt="Summer fashion sale for millennials",
    platform="facebook",
    variations=3
)

# Get real-time metrics
metrics = client.analytics.get_realtime_metrics(
    campaign_id=campaign.id,
    metrics=["impressions", "clicks", "conversions"]
)
```

### Node.js SDK Example

```javascript
const { HodosClient } = require('@hodos/marketing-sdk');

// Initialize client
const client = new HodosClient({ apiKey: 'your-api-key' });

// Create multi-platform campaign
const campaign = await client.campaigns.create({
  name: 'Summer Sale 2025',
  platforms: ['facebook', 'google', 'tiktok'],
  budget: 10000,
  objective: 'conversions'
});

// Set up real-time monitoring
client.websocket.connect();
client.websocket.subscribe('campaign_updates', campaign.id, (update) => {
  console.log('Campaign update:', update);
});

// Generate images with DALL-E 3
const images = await client.ai.generateImages({
  prompt: 'Modern summer fashion photography',
  count: 4,
  size: '1024x1024',
  style: 'photographic'
});
```

## 💡 Code Examples

### Complete Campaign Creation Flow

```python
import asyncio
from hodos import HodosClient

async def create_full_campaign():
    client = HodosClient(api_key="your-api-key")
    
    # 1. Generate campaign strategy with AI
    strategy = await client.agents.generate_optimization_plan(
        business_type="ecommerce",
        goal="increase_sales",
        budget=10000,
        duration_days=30
    )
    
    # 2. Create campaign across multiple platforms
    campaign = await client.campaigns.create_multi_platform(
        name="AI-Optimized Summer Campaign",
        platforms=strategy['recommended_platforms'],
        budget_allocation=strategy['budget_allocation'],
        targeting=strategy['targeting']
    )
    
    # 3. Generate ad creatives
    for platform in campaign.platforms:
        # Generate ad copy
        ad_copy = await client.ai.generate_ad_copy(
            campaign_id=campaign.id,
            platform=platform,
            variations=5
        )
        
        # Generate images
        images = await client.ai.generate_images(
            campaign_id=campaign.id,
            platform=platform,
            count=3
        )
        
        # Create ads
        await client.platforms.create_ads(
            campaign_id=campaign.id,
            platform=platform,
            creatives=ad_copy['variations'],
            images=images['urls']
        )
    
    # 4. Set up monitoring
    await client.monitoring.create_alert(
        campaign_id=campaign.id,
        metric="cpa",
        threshold=25.00,
        action="pause_if_exceeded"
    )
    
    # 5. Enable AI optimization
    await client.optimization.enable_auto_optimization(
        campaign_id=campaign.id,
        optimization_goals=["reduce_cpa", "increase_roas"],
        ai_agents=["budget_optimizer", "bid_strategist", "audience_architect"]
    )
    
    return campaign

# Run the campaign creation
campaign = asyncio.run(create_full_campaign())
print(f"Campaign created: {campaign.id}")
```

### Real-time Performance Monitoring

```javascript
const { HodosClient } = require('@hodos/marketing-sdk');

class CampaignMonitor {
  constructor(apiKey) {
    this.client = new HodosClient({ apiKey });
    this.alerts = new Map();
  }

  async startMonitoring(campaignId) {
    // Connect to WebSocket
    await this.client.websocket.connect();
    
    // Subscribe to campaign updates
    this.client.websocket.subscribe('campaign_metrics', campaignId, (metrics) => {
      this.processMetrics(campaignId, metrics);
    });
    
    // Subscribe to AI insights
    this.client.websocket.subscribe('ai_insights', campaignId, (insight) => {
      console.log(`AI Insight: ${insight.message}`);
      if (insight.action_required) {
        this.handleAIRecommendation(campaignId, insight);
      }
    });
    
    // Set up anomaly detection
    this.setupAnomalyDetection(campaignId);
  }
  
  async processMetrics(campaignId, metrics) {
    // Check performance thresholds
    if (metrics.cpa > 30) {
      await this.triggerAlert(campaignId, 'high_cpa', metrics.cpa);
    }
    
    if (metrics.conversion_rate < 0.01) {
      await this.triggerAlert(campaignId, 'low_conversion', metrics.conversion_rate);
    }
    
    // Log metrics
    console.log(`Campaign ${campaignId} Metrics:`, {
      impressions: metrics.impressions,
      clicks: metrics.clicks,
      conversions: metrics.conversions,
      spend: metrics.spend,
      cpa: metrics.cpa,
      roas: metrics.roas
    });
  }
  
  async handleAIRecommendation(campaignId, insight) {
    if (insight.type === 'budget_reallocation') {
      // Automatically apply AI recommendation
      await this.client.optimization.apply_recommendation(
        campaignId,
        insight.recommendation_id
      );
      console.log('Applied AI budget reallocation');
    }
  }
  
  async setupAnomalyDetection(campaignId) {
    await this.client.ai.enable_anomaly_detection(campaignId, {
      sensitivity: 'high',
      metrics: ['spend', 'conversions', 'cpa'],
      notification_channels: ['websocket', 'email']
    });
  }
  
  async triggerAlert(campaignId, alertType, value) {
    const key = `${campaignId}-${alertType}`;
    
    // Prevent alert spam
    if (this.alerts.has(key)) {
      const lastAlert = this.alerts.get(key);
      if (Date.now() - lastAlert < 300000) return; // 5 min cooldown
    }
    
    this.alerts.set(key, Date.now());
    
    // Send alert
    await this.client.alerts.create({
      campaign_id: campaignId,
      type: alertType,
      severity: 'warning',
      value: value,
      message: `Alert: ${alertType} detected with value ${value}`
    });
  }
}

// Usage
const monitor = new CampaignMonitor('your-api-key');
monitor.startMonitoring('camp_123');
```

### Advanced AI Content Generation Pipeline

```python
from hodos import HodosClient
import asyncio

class AIContentPipeline:
    def __init__(self, api_key):
        self.client = HodosClient(api_key=api_key)
    
    async def generate_campaign_content(self, brand_info, campaign_brief):
        """Generate complete campaign content using AI"""
        
        # 1. Generate campaign strategy
        strategy = await self.client.ai.generate_campaign_strategy(
            brand_info=brand_info,
            brief=campaign_brief,
            include_competitor_analysis=True
        )
        
        # 2. Generate content for each platform
        content = {}
        
        for platform in strategy['platforms']:
            content[platform] = await self.generate_platform_content(
                platform=platform,
                strategy=strategy,
                brand_info=brand_info
            )
        
        # 3. Generate landing pages
        landing_pages = await self.generate_landing_pages(
            strategy=strategy,
            brand_info=brand_info
        )
        
        # 4. Generate email sequences
        email_campaigns = await self.generate_email_campaigns(
            strategy=strategy,
            brand_info=brand_info
        )
        
        return {
            'strategy': strategy,
            'platform_content': content,
            'landing_pages': landing_pages,
            'email_campaigns': email_campaigns
        }
    
    async def generate_platform_content(self, platform, strategy, brand_info):
        """Generate platform-specific content"""
        
        tasks = []
        
        # Generate ad copy variations
        tasks.append(self.client.ai.generate_ad_copy(
            platform=platform,
            campaign_objective=strategy['objective'],
            target_audience=strategy['audience'],
            brand_voice=brand_info['voice'],
            variations=10,
            include_ab_test_variants=True
        ))
        
        # Generate visual content
        if platform in ['facebook', 'instagram', 'tiktok']:
            tasks.append(self.client.ai.generate_images(
                style=self.get_platform_style(platform),
                brand_guidelines=brand_info['visual_guidelines'],
                concepts=strategy['creative_concepts'],
                count=5,
                sizes=self.get_platform_sizes(platform)
            ))
        
        # Generate video scripts for video platforms
        if platform in ['youtube', 'tiktok']:
            tasks.append(self.client.ai.generate_video_scripts(
                platform=platform,
                duration=self.get_optimal_duration(platform),
                style=strategy['video_style'],
                count=3
            ))
        
        results = await asyncio.gather(*tasks)
        
        return {
            'ad_copy': results[0],
            'images': results[1] if len(results) > 1 else None,
            'video_scripts': results[2] if len(results) > 2 else None
        }
    
    def get_platform_style(self, platform):
        styles = {
            'facebook': 'professional_lifestyle',
            'instagram': 'aesthetic_modern',
            'tiktok': 'trendy_dynamic'
        }
        return styles.get(platform, 'professional')
    
    def get_platform_sizes(self, platform):
        sizes = {
            'facebook': ['1200x628', '1080x1080'],
            'instagram': ['1080x1080', '1080x1350', '1080x1920'],
            'tiktok': ['1080x1920']
        }
        return sizes.get(platform, ['1200x630'])
    
    def get_optimal_duration(self, platform):
        durations = {
            'youtube': 120,  # 2 minutes
            'tiktok': 30     # 30 seconds
        }
        return durations.get(platform, 60)

# Usage
async def main():
    pipeline = AIContentPipeline('your-api-key')
    
    brand_info = {
        'name': 'EcoTech Solutions',
        'industry': 'sustainable_technology',
        'voice': {
            'tone': 'innovative_yet_approachable',
            'personality': ['forward_thinking', 'environmentally_conscious', 'trustworthy']
        },
        'visual_guidelines': {
            'colors': ['#00A651', '#FFFFFF', '#333333'],
            'style': 'modern_minimal'
        }
    }
    
    campaign_brief = {
        'objective': 'product_launch',
        'product': 'Solar-powered smartphone charger',
        'target_audience': {
            'demographics': {
                'age_range': [25, 45],
                'interests': ['sustainability', 'technology', 'outdoor_activities']
            }
        },
        'budget': 50000,
        'duration': 60  # days
    }
    
    campaign_content = await pipeline.generate_campaign_content(
        brand_info=brand_info,
        campaign_brief=campaign_brief
    )
    
    print(f"Generated content for {len(campaign_content['platform_content'])} platforms")
    print(f"Created {len(campaign_content['landing_pages'])} landing pages")
    print(f"Designed {len(campaign_content['email_campaigns'])} email campaigns")

asyncio.run(main())
```

## 🔗 Additional Resources

- **Interactive API Explorer**: [api.hodos.marketing/docs](https://api.hodos.marketing/docs)
- **Postman Collection**: [Download](https://api.hodos.marketing/docs/postman)
- **OpenAPI Specification**: [Download](https://api.hodos.marketing/docs/openapi.json)
- **Status Page**: [status.hodos.marketing](https://status.hodos.marketing)
- **Developer Forum**: [developers.hodos.marketing](https://developers.hodos.marketing)
- **Video Tutorials**: [YouTube Channel](https://youtube.com/hodos-marketing)

## 📞 Support

- **Developer Support**: developers@hodos.marketing
- **API Issues**: api-support@hodos.marketing
- **Security Reports**: security@hodos.marketing
- **24/7 Enterprise Support**: enterprise@hodos.marketing

---

**© 2025 HODOS Marketing. API Documentation v1.0**