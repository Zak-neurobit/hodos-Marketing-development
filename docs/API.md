# HODOS Marketing API Documentation

**Purpose:** Complete API reference with examples and authentication  
**Audience:** Developers, integrators, API consumers  
**Base URL:** `https://api.yourdomain.com/api/v1`  
**Version:** 2.1.0  
**Last Updated:** 2025-01-10

## Overview

The HODOS Marketing API provides programmatic access to all platform features including
campaign management, AI content generation, analytics, and platform integrations.
All endpoints return JSON responses and follow RESTful conventions.

## Quick Start

```bash
# Get your API key from the dashboard
API_KEY="your-api-key-here"

# Test API connectivity
curl -H "Authorization: Bearer $API_KEY" \
  https://api.yourdomain.com/api/v1/health

# Expected response:
# {"status": "healthy", "version": "2.1.0", "uptime": "24h 30m"}
```

## Authentication

### API Key Authentication

All API requests require authentication using Bearer tokens:

```bash
curl -H "Authorization: Bearer YOUR_API_KEY" \
  -H "Content-Type: application/json" \
  https://api.yourdomain.com/api/v1/campaigns
```

### JWT Authentication

For web applications, use JWT tokens:

```javascript
// Login to get JWT token
const response = await fetch('/api/v1/auth/login', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    email: 'user@example.com',
    password: 'securepassword'
  })
});

const { access_token } = await response.json();

// Use token for subsequent requests
const campaignsResponse = await fetch('/api/v1/campaigns', {
  headers: { 'Authorization': `Bearer ${access_token}` }
});
```

### Rate Limits

- **Standard Plan**: 1,000 requests per hour
- **Pro Plan**: 10,000 requests per hour
- **Enterprise**: Unlimited

Rate limit headers are included in all responses:

```http
X-RateLimit-Limit: 1000
X-RateLimit-Remaining: 999
X-RateLimit-Reset: 1641024000
```

## Error Handling

### Error Response Format

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Invalid request data",
    "details": {
      "field": "budget",
      "reason": "Must be greater than 0"
    }
  },
  "request_id": "req_123456789"
}
```

### HTTP Status Codes

| Code | Meaning | Description |
|------|---------|-------------|
| 200 | OK | Request successful |
| 201 | Created | Resource created |
| 400 | Bad Request | Invalid request data |
| 401 | Unauthorized | Invalid or missing token |
| 403 | Forbidden | Insufficient permissions |
| 404 | Not Found | Resource not found |
| 429 | Too Many Requests | Rate limit exceeded |
| 500 | Internal Server Error | Server error |

## Core Endpoints

### Health Check

`GET /health**

Check API health and status.

```bash
curl https://api.yourdomain.com/api/v1/health
```

Response:

```json
{
  "status": "healthy",
  "version": "2.1.0",
  "uptime": "7d 12h 34m",
  "database": "connected",
  "redis": "connected",
  "ai_agents": 48
}
```

### User Management

`GET /users/me**

Get current user information.

```bash
curl -H "Authorization: Bearer $API_KEY" \
  https://api.yourdomain.com/api/v1/users/me
```

Response:

```json
{
  "id": "user_123",
  "email": "user@example.com",
  "first_name": "John",
  "last_name": "Doe",
  "workspace": {
    "id": "ws_456",
    "name": "My Agency",
    "role": "owner"
  },
  "plan": "pro",
  "credits_remaining": 1500
}
```

## Campaign Management

### List Campaigns

`GET /campaigns**

Retrieve all campaigns for the current workspace.

Parameters:

| Parameter | Type | Description | Default |
|-----------|------|-------------|---------|
| `status` | string | Filter by status | all |
| `platform` | string | Filter by platform | all |
| `limit` | integer | Number of results | 20 |
| `offset` | integer | Pagination offset | 0 |

```bash
curl -H "Authorization: Bearer $API_KEY" \
  "https://api.yourdomain.com/api/v1/campaigns?status=active&limit=10"
```

Response:

```json
{
  "campaigns": [
    {
      "id": "camp_789",
      "name": "Summer Sale Campaign",
      "status": "active",
      "type": "conversion",
      "platforms": ["facebook", "google"],
      "budget": {
        "total": 5000.00,
        "spent": 1250.50,
        "remaining": 3749.50
      },
      "performance": {
        "impressions": 45000,
        "clicks": 1200,
        "conversions": 45,
        "ctr": 2.67,
        "cpc": 1.04,
        "roas": 3.2
      },
      "created_at": "2024-01-15T10:30:00Z",
      "updated_at": "2024-01-20T15:45:00Z"
    }
  ],
  "total": 1,
  "limit": 10,
  "offset": 0
}
```

### Create Campaign

`POST /campaigns**

Create a new marketing campaign.

Request Body:

```json
{
  "name": "Q1 Product Launch",
  "type": "conversion",
  "platforms": ["facebook", "google", "tiktok"],
  "budget": {
    "total": 10000.00,
    "daily": 333.33,
    "type": "lifetime"
  },
  "targeting": {
    "age_range": [25, 55],
    "interests": ["marketing", "business", "technology"],
    "locations": ["US", "CA", "UK"]
  },
  "schedule": {
    "start_date": "2024-02-01",
    "end_date": "2024-02-29"
  },
  "ai_optimization": true
}
```

Response:

```json
{
  "id": "camp_890",
  "name": "Q1 Product Launch",
  "status": "draft",
  "created_at": "2024-01-25T14:20:00Z",
  "message": "Campaign created successfully. AI optimization enabled."
}
```

### Get Campaign Details

`GET /campaigns/{campaign_id}**

Retrieve detailed information about a specific campaign.

```bash
curl -H "Authorization: Bearer $API_KEY" \
  https://api.yourdomain.com/api/v1/campaigns/camp_789
```

Response:

```json
{
  "id": "camp_789",
  "name": "Summer Sale Campaign",
  "status": "active",
  "type": "conversion",
  "platforms": ["facebook", "google"],
  "targeting": {
    "age_range": [25, 45],
    "interests": ["fashion", "lifestyle"],
    "locations": ["US", "CA"]
  },
  "creatives": [
    {
      "id": "creative_123",
      "type": "image",
      "url": "https://assets.hodos.com/creative_123.jpg",
      "headline": "Summer Sale - Up to 50% Off",
      "description": "Don't miss our biggest sale of the year!"
    }
  ],
  "performance_history": [
    {
      "date": "2024-01-20",
      "impressions": 5000,
      "clicks": 150,
      "conversions": 8,
      "spend": 156.50
    }
  ]
}
```

### Update Campaign

`PUT /campaigns/{campaign_id}**

Update an existing campaign.

```bash
curl -X PUT \
  -H "Authorization: Bearer $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"budget": {"daily": 500.00}, "status": "paused"}' \
  https://api.yourdomain.com/api/v1/campaigns/camp_789
```

Response:

```json
{
  "id": "camp_789",
  "message": "Campaign updated successfully",
  "updated_at": "2024-01-25T16:30:00Z"
}
```

### Delete Campaign

`DELETE /campaigns/{campaign_id}**

Delete a campaign (cannot be undone).

```bash
curl -X DELETE \
  -H "Authorization: Bearer $API_KEY" \
  https://api.yourdomain.com/api/v1/campaigns/camp_789
```

Response:

```json
{
  "message": "Campaign deleted successfully"
}
```

## AI Content Generation

### Generate Ad Copy

`POST /ai-content/generate/ad-copy**

Generate AI-powered ad copy for your campaigns.

Request Body:

```json
{
  "platform": "facebook",
  "campaign_type": "conversion",
  "product_info": {
    "name": "Smart Fitness Tracker",
    "category": "Wearables",
    "price": 199.99,
    "key_features": ["Heart rate monitoring", "GPS tracking", "7-day battery"]
  },
  "target_audience": {
    "age_range": [25, 45],
    "interests": ["fitness", "health", "technology"],
    "tone": "energetic"
  },
  "variations": 5
}
```

Response:

```json
{
  "generated_copy": [
    {
      "headline": "Transform Your Fitness Journey Today",
      "description": "Track heart rate, GPS, and enjoy 7 days battery life.",
      "cta": "Shop Now",
      "performance_score": 8.7
    },
    {
      "headline": "Never Miss a Beat - Literally",
      "description": "Advanced heart rate monitoring + GPS in one device.",
      "cta": "Get Yours",
      "performance_score": 8.2
    }
  ],
  "usage": {
    "tokens_used": 245,
    "cost": 0.0012
  }
}
```

### Generate Images

`POST /ai-content/generate/image**

Generate AI images for your campaigns.

Request Body:

```json
{
  "prompt": "Modern fitness tracker on wrist, active lifestyle, bright colors",
  "style": "photorealistic",
  "dimensions": "1080x1080",
  "quantity": 3
}
```

Response:

```json
{
  "images": [
    {
      "id": "img_123",
      "url": "https://assets.hodos.com/generated/img_123.jpg",
      "thumbnail": "https://assets.hodos.com/generated/thumb_123.jpg",
      "dimensions": "1080x1080"
    }
  ],
  "usage": {
    "credits_used": 3,
    "cost": 0.15
  }
}
```

### Optimize Content

`POST /ai-content/optimize**

Optimize existing content for better performance.

Request Body:

```json
{
  "content_type": "ad_copy",
  "original_content": {
    "headline": "Buy Our Product Now",
    "description": "It's really good and cheap"
  },
  "platform": "google",
  "campaign_goal": "conversions"
}
```

Response:

```json
{
  "optimized_content": {
    "headline": "Transform Your Life with Premium Quality at 50% Off",
    "description": "Join thousands of satisfied customers."
  },
  "improvements": [
    "Added emotional appeal",
    "Included social proof",
    "Created urgency with limited time offer"
  ],
  "performance_prediction": {
    "ctr_improvement": "35%",
    "conversion_rate_improvement": "28%"
  }
}
```

## Analytics and Reporting

### Get Campaign Analytics

`GET /analytics/campaigns/{campaign_id}**

Retrieve detailed analytics for a specific campaign.

Parameters:

| Parameter | Type | Description | Default |
|-----------|------|-------------|---------|
| `start_date` | date | Start date (YYYY-MM-DD) | 30 days ago |
| `end_date` | date | End date (YYYY-MM-DD) | today |
| `granularity` | string | Data granularity (day/hour) | day |
| `metrics` | string | Comma-separated metrics | all |

```bash
curl -H "Authorization: Bearer $API_KEY" \
  "https://api.yourdomain.com/api/v1/analytics/campaigns/camp_789?start_date=2024-01-01&end_date=2024-01-31"
```

Response:

```json
{
  "campaign_id": "camp_789",
  "date_range": {
    "start": "2024-01-01",
    "end": "2024-01-31"
  },
  "summary": {
    "impressions": 125000,
    "clicks": 3750,
    "conversions": 112,
    "spend": 2850.75,
    "revenue": 8960.00,
    "ctr": 3.0,
    "cpc": 0.76,
    "cpa": 25.46,
    "roas": 3.14
  },
  "daily_data": [
    {
      "date": "2024-01-01",
      "impressions": 4200,
      "clicks": 126,
      "conversions": 4,
      "spend": 95.76
    }
  ],
  "platform_breakdown": {
    "facebook": {
      "spend": 1425.38,
      "conversions": 56,
      "roas": 3.5
    },
    "google": {
      "spend": 1425.37,
      "conversions": 56,
      "roas": 2.8
    }
  }
}
```

### Get Workspace Analytics

`GET /analytics/workspace**

Get overall workspace performance metrics.

```bash
curl -H "Authorization: Bearer $API_KEY" \
  https://api.yourdomain.com/api/v1/analytics/workspace
```

Response:

```json
{
  "workspace_id": "ws_456",
  "period": "last_30_days",
  "summary": {
    "total_campaigns": 12,
    "active_campaigns": 8,
    "total_spend": 15750.00,
    "total_revenue": 47250.00,
    "overall_roas": 3.0,
    "total_conversions": 387
  },
  "top_performing_campaigns": [
    {
      "campaign_id": "camp_789",
      "name": "Summer Sale Campaign",
      "roas": 4.2,
      "conversions": 89
    }
  ],
  "platform_performance": {
    "facebook": {"spend": 7875.00, "roas": 3.2},
    "google": {"spend": 5250.00, "roas": 2.8},
    "tiktok": {"spend": 2625.00, "roas": 2.5}
  }
}
```

## Platform Integrations

### Facebook Ads

`GET /platforms/facebook/accounts**

List connected Facebook ad accounts.

```bash
curl -H "Authorization: Bearer $API_KEY" \
  https://api.yourdomain.com/api/v1/platforms/facebook/accounts
```

Response:

```json
{
  "accounts": [
    {
      "id": "act_123456789",
      "name": "My Business Ad Account",
      "currency": "USD",
      "status": "ACTIVE",
      "timezone": "America/New_York",
      "balance": 1500.75
    }
  ]
}
```

`POST /platforms/facebook/campaigns**

Create a Facebook campaign through the API.

```json
{
  "account_id": "act_123456789",
  "name": "Facebook Campaign via API",
  "objective": "CONVERSIONS",
  "budget": {
    "daily_budget": 100.00
  },
  "targeting": {
    "age_min": 25,
    "age_max": 55,
    "interests": ["fitness", "health"]
  }
}
```

### Google Ads

`GET /platforms/google/accounts**

List Google Ads accounts.

```bash
curl -H "Authorization: Bearer $API_KEY" \
  https://api.yourdomain.com/api/v1/platforms/google/accounts
```

Response:

```json
{
  "accounts": [
    {
      "id": "123-456-7890",
      "name": "My Google Ads Account",
      "currency": "USD",
      "status": "ENABLED"
    }
  ]
}
```

### TikTok Ads

`GET /platforms/tiktok/accounts**

List TikTok ad accounts.

```bash
curl -H "Authorization: Bearer $API_KEY" \
  https://api.yourdomain.com/api/v1/platforms/tiktok/accounts
```

## AI Agents

### List Active Agents

`GET /ai-agents**

Get list of all active AI agents and their status.

```bash
curl -H "Authorization: Bearer $API_KEY" \
  https://api.yourdomain.com/api/v1/ai-agents
```

Response:

```json
{
  "agents": [
    {
      "id": "agent_campaign_strategy",
      "name": "Campaign Strategy Agent",
      "status": "active",
      "current_tasks": 3,
      "success_rate": 0.94,
      "last_activity": "2024-01-25T16:45:00Z"
    },
    {
      "id": "agent_content_generator",
      "name": "Content Generator Agent", 
      "status": "active",
      "current_tasks": 7,
      "success_rate": 0.89,
      "last_activity": "2024-01-25T16:30:00Z"
    }
  ]
}
```

### Execute Agent Task

`POST /ai-agents/{agent_id}/tasks**

Execute a specific task with an AI agent.

```json
{
  "task_type": "campaign_analysis",
  "parameters": {
    "campaign_id": "camp_789",
    "analysis_depth": "comprehensive",
    "include_recommendations": true
  }
}
```

Response:

```json
{
  "task_id": "task_456",
  "status": "queued",
  "estimated_completion": "2024-01-25T17:00:00Z",
  "message": "Task queued for execution by Campaign Strategy Agent"
}
```

### Get Task Results

`GET /ai-agents/tasks/{task_id}**

Get results from a completed agent task.

```bash
curl -H "Authorization: Bearer $API_KEY" \
  https://api.yourdomain.com/api/v1/ai-agents/tasks/task_456
```

Response:

```json
{
  "task_id": "task_456",
  "status": "completed",
  "result": {
    "analysis": {
      "performance_score": 8.5,
      "key_insights": [
        "CTR is 23% above industry average",
        "Weekend performance significantly higher"
      ],
      "recommendations": [
        "Increase weekend budget allocation by 35%",
        "Test additional creative variations"
      ]
    }
  },
  "execution_time": "00:02:34",
  "completed_at": "2024-01-25T16:47:34Z"
}
```

## Webhooks

### Register Webhook

`POST /webhooks**

Register a webhook URL for real-time notifications.

```json
{
  "url": "https://yourapp.com/webhooks/hodos",
  "events": ["campaign.created", "campaign.performance_alert", "task.completed"],
  "secret": "your-webhook-secret"
}
```

Response:

```json
{
  "webhook_id": "wh_123",
  "url": "https://yourapp.com/webhooks/hodos",
  "status": "active",
  "created_at": "2024-01-25T17:00:00Z"
}
```

### Webhook Events

**Campaign Events:**

- `campaign.created` - New campaign created
- `campaign.updated` - Campaign modified
- `campaign.performance_alert` - Performance threshold reached

**AI Agent Events:**

- `task.started` - Agent task started
- `task.completed` - Agent task finished
- `task.failed` - Agent task failed

**Example Webhook Payload:**

```json
{
  "event": "campaign.performance_alert",
  "timestamp": "2024-01-25T17:05:00Z",
  "data": {
    "campaign_id": "camp_789",
    "alert_type": "high_cpc",
    "current_cpc": 2.50,
    "threshold_cpc": 2.00,
    "recommendation": "Review and optimize targeting"
  }
}
```

## SDK Examples

### Python SDK

```python
from hodos_api import HodosClient

# Initialize client
client = HodosClient(api_key="your-api-key")

# Create campaign
campaign = client.campaigns.create({
    "name": "Python API Test",
    "type": "conversion",
    "platforms": ["facebook", "google"],
    "budget": {"total": 1000.00}
})

# Generate content
content = client.ai_content.generate_ad_copy({
    "platform": "facebook",
    "product_info": {"name": "Test Product"},
    "variations": 3
})

# Get analytics
analytics = client.analytics.get_campaign_performance(
    campaign_id=campaign["id"],
    start_date="2024-01-01"
)
```

### JavaScript SDK

```javascript
import { HodosAPI } from '@hodos/api-client';

const client = new HodosAPI({
  apiKey: 'your-api-key',
  baseURL: 'https://api.yourdomain.com/api/v1'
});

// Create campaign
const campaign = await client.campaigns.create({
  name: 'JavaScript API Test',
  type: 'conversion',
  platforms: ['facebook', 'google'],
  budget: { total: 1000.00 }
});

// Generate AI content
const content = await client.aiContent.generateAdCopy({
  platform: 'facebook',
  productInfo: { name: 'Test Product' },
  variations: 3
});

// Get analytics
const analytics = await client.analytics.getCampaignPerformance(
  campaign.id,
  { startDate: '2024-01-01' }
);
```

### cURL Examples

**Create Campaign:**

```bash
curl -X POST \
  -H "Authorization: Bearer $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "cURL Test Campaign",
    "type": "conversion",
    "platforms": ["facebook"],
    "budget": {"total": 500.00}
  }' \
  https://api.yourdomain.com/api/v1/campaigns
```

**Generate Content:**

```bash
curl -X POST \
  -H "Authorization: Bearer $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "platform": "facebook",
    "product_info": {"name": "Test Product"},
    "variations": 2
  }' \
  https://api.yourdomain.com/api/v1/ai-content/generate/ad-copy
```

## Best Practices

### Request Optimization

1. **Use pagination** for large datasets
2. **Batch requests** when possible
3. **Cache responses** to reduce API calls
4. **Use webhooks** for real-time updates

### Request Error Handling

```javascript
try {
  const campaign = await client.campaigns.create(campaignData);
} catch (error) {
  if (error.status === 429) {
    // Rate limit exceeded - implement backoff
    await new Promise(resolve => setTimeout(resolve, 60000));
    // Retry request
  } else if (error.status === 400) {
    // Validation error - fix data and retry
    console.log('Validation errors:', error.details);
  } else {
    // Other errors
    console.error('API Error:', error.message);
  }
}
```

### Security

1. **Never expose API keys** in client-side code
2. **Use HTTPS** for all requests
3. **Validate webhook signatures**
4. **Implement request timeouts**
5. **Rotate API keys** regularly

## Postman Collection

Import our Postman collection for easy testing:

```bash
# Download collection
curl -o hodos-api.postman_collection.json \
  https://docs.hodos.marketing/postman/collection.json

# Import into Postman and set environment variables:
# - api_key: Your API key
# - base_url: https://api.yourdomain.com/api/v1
```

## Support

- **API Documentation**: <https://docs.hodos.marketing/api>
- **Status Page**: <https://status.hodos.marketing>
- **Support Email**: <api-support@hodos.marketing>
- **Developer Discord**: <https://discord.gg/hodos-dev>

---

This API documentation provides everything you need to integrate HODOS Marketing
into your applications and workflows. For additional examples and use cases,
visit our developer portal.
