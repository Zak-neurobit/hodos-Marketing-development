# HODOS Marketing API Reference

## Overview

The HODOS Marketing API provides comprehensive access to AI-powered marketing automation capabilities. Built on FastAPI with OpenAPI documentation, the API supports 40+ endpoints organized into logical categories for campaign management, AI agent orchestration, analytics, and legal industry compliance.

**Base URL:** `https://api.hodos.ai`  
**Current Version:** v1  
**Last Updated:** 2025-01-03

## Authentication

### JWT Bearer Authentication

**Endpoint:** `POST /api/v1/auth/token`

**Request Body:**

```json
{
    "username": "user@example.com",
    "password": "your-password"
}
```

**Response:**

```json
{
    "access_token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
    "token_type": "bearer"
}
```

**Usage:**  
Include the token in the Authorization header:

```text
Authorization: Bearer your-access-token
```

### OAuth2 SSO

- **Google OAuth:** `GET /api/v1/auth/google`
- **Microsoft Azure AD:** `GET /api/v1/auth/microsoft`

### API Keys

**Endpoint:** `POST /api/v1/api-keys`  
**Purpose:** Programmatic access for integrations  
**Scopes:** campaigns, analytics, agents, read-only

## Rate Limiting

### Limits by Tier

| Tier | Hourly Limit | Burst Limit |
|------|--------------|-------------|
| Authenticated | 1,000 requests | 100/minute |
| API Key | 5,000 requests | 200/minute |
| Enterprise | Custom | Custom |

### Rate Limit Headers

- `X-RateLimit-Remaining`: Requests remaining in current window
- `X-RateLimit-Reset`: Unix timestamp when limit resets
- `X-RateLimit-Retry-After`: Seconds to wait before retry (when limited)

## Core Endpoints

### Authentication Endpoints

#### Register New User

**POST** `/api/v1/auth/register`

Creates a new user account.

**Request Body:**

```json
{
    "email": "user@example.com",
    "password": "secure-password-123",
    "full_name": "John Doe"
}
```

**Response:**

```json
{
    "id": "uuid-string",
    "email": "user@example.com",
    "full_name": "John Doe",
    "is_active": true,
    "created_at": "2025-01-03T10:00:00Z"
}
```

#### Get Current User

**GET** `/api/v1/auth/me`

Returns current user information.

**Headers:** `Authorization: Bearer token`

**Response:**

```json
{
    "id": "uuid-string",
    "email": "user@example.com", 
    "full_name": "John Doe",
    "roles": ["user", "workspace:owner"]
}
```

### Workspace Management

#### List Workspaces

**GET** `/api/v1/workspaces`

Returns user's accessible workspaces.

**Headers:** `Authorization: Bearer token`

**Response:**

```json
{
    "workspaces": [
        {
            "id": "workspace-uuid",
            "name": "My Law Firm",
            "description": "Personal injury practice",
            "created_at": "2025-01-01T00:00:00Z"
        }
    ]
}
```

#### Create Workspace

**POST** `/api/v1/workspaces`

Creates a new workspace.

**Request Body:**

```json
{
    "name": "New Law Firm",
    "description": "Criminal defense practice",
    "law_firm_data": {
        "practice_areas": ["criminal_defense"],
        "jurisdiction": "CA",
        "bar_number": "123456"
    }
}
```

#### Get Workspace Details

**GET** `/api/v1/workspaces/{workspace_id}`

Returns detailed workspace information including members and settings.

**Path Parameters:**

- `workspace_id` (string, required): Workspace UUID

### Campaign Management

#### List Campaigns

**GET** `/api/v1/campaigns`

Returns campaigns for a workspace.

**Query Parameters:**

- `workspace_id` (string, required): Workspace UUID
- `platform` (string, optional): Filter by platform (google_ads, facebook, etc.)
- `status` (string, optional): Filter by status (active, paused, etc.)
- `limit` (integer, optional): Results limit (default: 50, max: 100)
- `offset` (integer, optional): Results offset (default: 0)

**Response:**

```json
{
    "campaigns": [
        {
            "id": "campaign-uuid",
            "workspace_id": "workspace-uuid", 
            "name": "Personal Injury - Car Accidents",
            "platform": "google_ads",
            "status": "active",
            "daily_budget": 500.00,
            "lifetime_budget": null,
            "impressions": 12500,
            "clicks": 250,
            "conversions": 15,
            "spend": 1250.00,
            "created_at": "2025-01-01T00:00:00Z",
            "updated_at": "2025-01-03T10:00:00Z"
        }
    ],
    "total": 5,
    "has_more": false
}
```

#### Create Campaign

**POST** `/api/v1/campaigns`

Creates a new advertising campaign.

**Permissions Required:** `campaign:create`

**Request Body:**

```json
{
    "workspace_id": "workspace-uuid",
    "name": "Personal Injury - Car Accidents",
    "platform": "google_ads",
    "daily_budget": 500.00,
    "targeting": {
        "location": "Los Angeles, CA",
        "keywords": ["car accident lawyer", "personal injury attorney"],
        "age_range": [25, 65]
    },
    "config": {
        "bid_strategy": "target_cpa",
        "target_cpa": 150.00
    }
}
```

**Response:**

```json
{
    "id": "campaign-uuid",
    "name": "Personal Injury - Car Accidents", 
    "platform": "google_ads",
    "status": "draft",
    "created_at": "2025-01-03T10:00:00Z"
}
```

#### Update Campaign

**PUT** `/api/v1/campaigns/{campaign_id}`

Updates an existing campaign.

**Permissions Required:** `campaign:edit`

**Path Parameters:**

- `campaign_id` (string, required): Campaign UUID

**Request Body:**

```json
{
    "name": "Updated Campaign Name",
    "status": "paused", 
    "daily_budget": 750.00,
    "targeting": {
        "location": "Los Angeles, CA; San Diego, CA"
    }
}
```

#### Get Campaign Performance

**GET** `/api/v1/campaigns/{campaign_id}/performance`

Returns performance metrics for a campaign.

**Query Parameters:**

- `date_from` (string, optional): Start date (YYYY-MM-DD)
- `date_to` (string, optional): End date (YYYY-MM-DD)

**Response:**

```json
{
    "impressions": 12500,
    "clicks": 250, 
    "conversions": 15,
    "spend": 1250.00,
    "ctr": 2.0,
    "cpc": 5.00,
    "cpa": 83.33,
    "roas": 4.8,
    "daily_breakdown": [
        {
            "date": "2025-01-01",
            "impressions": 2500,
            "clicks": 50,
            "spend": 250.00
        }
    ]
}
```

### AI Agent Endpoints

#### Campaign Analysis

**POST** `/api/v1/agents/analyze-campaign`

Triggers AI-powered campaign analysis.

**Request Body:**

```json
{
    "campaign_id": "campaign-uuid",
    "deep_analysis": true
}
```

**Response:**

```json
{
    "status": "processing",
    "task_id": "analysis_campaign-uuid_1704276000",
    "timestamp": "2025-01-03T10:00:00Z"
}
```

#### Budget Optimization

**POST** `/api/v1/agents/optimize-budget`

AI-powered budget allocation optimization.

**Request Body:**

```json
{
    "workspace_id": "workspace-uuid",
    "campaign_ids": ["campaign-1", "campaign-2"],
    "total_budget": 5000.00,
    "optimization_goal": "conversions"
}
```

**Response:**

```json
{
    "status": "completed",
    "task_id": "optimization_uuid",
    "recommendations": [
        {
            "campaign_id": "campaign-1",
            "current_budget": 2000.00,
            "recommended_budget": 2800.00,
            "reason": "High conversion rate, low competition"
        }
    ]
}
```

#### Content Generation

**POST** `/api/v1/agents/generate-content`

AI content generation for marketing campaigns.

**Request Body:**

```json
{
    "content_type": "ad_copy",
    "platform": "google_ads",
    "audience": {
        "location": "California",
        "practice_area": "personal_injury",
        "demographics": "ages 25-65"
    },
    "brand_voice": "professional, trustworthy, results-focused",
    "legal_compliance": true
}
```

**Response:**

```json
{
    "content": "Injured in an Accident? Get the Legal Help You Deserve. Free Consultation. No Fees Unless We Win.",
    "variants": [
        "Car Accident? Know Your Rights. Experienced Personal Injury Lawyers. Call Now.",
        "Serious Injury? Maximum Compensation. Proven Track Record. Free Case Review."
    ],
    "compliance_check": {
        "is_compliant": true,
        "required_disclaimers": ["No guarantee of outcome"],
        "jurisdiction_notes": "CA bar compliant"
    }
}
```

## Error Responses

### Error Format

All errors follow this format:

```json
{
    "error": "Error description",
    "details": {},
    "request_id": "req_123456789"
}
```

### HTTP Status Codes

| Code | Name | Description |
|------|------|-------------|
| 400 | Bad Request | Invalid request data or parameters |
| 401 | Unauthorized | Authentication required or invalid credentials |
| 403 | Forbidden | Insufficient permissions for requested action |
| 404 | Not Found | Requested resource not found |
| 429 | Too Many Requests | Rate limit exceeded |
| 500 | Internal Server Error | Internal server error |

### Common Error Examples

**401 Unauthorized:**

```json
{
    "error": "Authentication required",
    "auth_url": "/api/v1/auth/token"
}
```

**403 Forbidden:**

```json
{
    "error": "Insufficient permissions",
    "required_permissions": ["campaign:create"]
}
```

**429 Rate Limited:**

```json
{
    "error": "Rate limit exceeded", 
    "retry_after": 60,
    "limit": 1000
}
```

## Pagination

### Offset-Based Pagination

**Parameters:**

- `limit`: Number of results per page (max: 100)
- `offset`: Number of results to skip

**Response Format:**

```json
{
    "data": [],
    "total": 250,
    "limit": 50,
    "offset": 0,
    "has_more": true
}
```

### Cursor-Based Pagination

**Parameters:**

- `cursor`: Pagination cursor from previous response
- `limit`: Number of results per page

**Response Format:**

```json
{
    "data": [],
    "next_cursor": "cursor_string",
    "has_more": true
}
```

## SDK Examples

### Python SDK Example

```python
import httpx
import asyncio

class HODOSClient:
    def __init__(self, api_key: str, base_url: str = "https://api.hodos.ai"):
        self.api_key = api_key
        self.base_url = base_url
        self.client = httpx.AsyncClient()
    
    async def authenticate(self, email: str, password: str):
        response = await self.client.post(
            f"{self.base_url}/api/v1/auth/token",
            data={"username": email, "password": password}
        )
        data = response.json()
        self.client.headers.update({
            "Authorization": f"Bearer {data['access_token']}"
        })
        return data
    
    async def create_campaign(self, workspace_id: str, campaign_data: dict):
        response = await self.client.post(
            f"{self.base_url}/api/v1/campaigns",
            json={
                "workspace_id": workspace_id,
                **campaign_data
            }
        )
        return response.json()
    
    async def analyze_campaign(self, campaign_id: str):
        response = await self.client.post(
            f"{self.base_url}/api/v1/agents/analyze-campaign",
            json={"campaign_id": campaign_id, "deep_analysis": True}
        )
        return response.json()

# Usage example
async def main():
    client = HODOSClient(api_key="your-api-key")
    
    # Authenticate
    await client.authenticate("user@lawfirm.com", "password")
    
    # Create campaign
    campaign = await client.create_campaign(
        workspace_id="workspace-uuid",
        campaign_data={
            "name": "Personal Injury - Car Accidents",
            "platform": "google_ads",
            "daily_budget": 500.00,
            "targeting": {
                "location": "Los Angeles, CA",
                "keywords": ["car accident lawyer", "personal injury attorney"]
            }
        }
    )
    
    # Analyze campaign
    analysis = await client.analyze_campaign(campaign["id"])
    print(f"Analysis task: {analysis['task_id']}")

asyncio.run(main())
```

### JavaScript SDK Example

```javascript
class HODOSClient {
    constructor(apiKey, baseUrl = 'https://api.hodos.ai') {
        this.apiKey = apiKey;
        this.baseUrl = baseUrl;
        this.headers = {
            'Content-Type': 'application/json'
        };
    }
    
    async authenticate(email, password) {
        const response = await fetch(`${this.baseUrl}/api/v1/auth/token`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
            body: new URLSearchParams({
                username: email,
                password: password
            })
        });
        
        const data = await response.json();
        this.headers.Authorization = `Bearer ${data.access_token}`;
        return data;
    }
    
    async getCampaigns(workspaceId, filters = {}) {
        const params = new URLSearchParams({
            workspace_id: workspaceId,
            ...filters
        });
        
        const response = await fetch(
            `${this.baseUrl}/api/v1/campaigns?${params}`,
            { headers: this.headers }
        );
        
        return response.json();
    }
    
    async generateContent(contentType, options = {}) {
        const response = await fetch(`${this.baseUrl}/api/v1/agents/generate-content`, {
            method: 'POST',
            headers: this.headers,
            body: JSON.stringify({
                content_type: contentType,
                legal_compliance: true,
                ...options
            })
        });
        
        return response.json();
    }
}

// Usage
const client = new HODOSClient('your-api-key');

// Authenticate and generate legal-compliant ad copy
async function createLegalAdCopy() {
    await client.authenticate('user@lawfirm.com', 'password');
    
    const content = await client.generateContent('ad_copy', {
        platform: 'google_ads',
        audience: {
            location: 'California',
            practice_area: 'personal_injury'
        },
        brand_voice: 'professional, trustworthy, results-focused'
    });
    
    console.log('Generated ad copy:', content.content);
    console.log('Compliance status:', content.compliance_check);
}
```

## Webhook Events

### Available Events

#### campaign.created

Triggered when a new campaign is created.

**Payload:**

```json
{
    "event": "campaign.created",
    "workspace_id": "workspace-uuid",
    "campaign": {
        "id": "campaign-uuid",
        "name": "Personal Injury Campaign",
        "platform": "google_ads"
    },
    "timestamp": "2025-01-03T10:00:00Z"
}
```

#### campaign.performance_alert

Triggered when campaign performance crosses a threshold.

**Payload:**

```json
{
    "event": "campaign.performance_alert",
    "campaign_id": "campaign-uuid",
    "alert_type": "budget_exceeded",
    "metrics": {
        "current_spend": 1050.00,
        "daily_budget": 1000.00
    },
    "threshold": {
        "type": "daily_budget",
        "value": 1000.00
    }
}
```

#### compliance.violation

Triggered when compliance violation is detected.

**Payload:**

```json
{
    "event": "compliance.violation",
    "content_id": "content-uuid",
    "violation_type": "misleading_claim",
    "severity": "high",
    "details": {
        "content": "We guarantee we'll win your case!",
        "issue": "Outcome guarantees not permitted"
    }
}
```

### Webhook Verification

Webhooks are signed using HMAC-SHA256. Verify the signature using the `X-HODOS-Signature-256` header.

**Header Format:** `sha256=<signature>`

**Verification Example (Python):**

```python
import hmac
import hashlib

def verify_webhook(payload, signature, secret):
    expected = hmac.new(
        secret.encode(), 
        payload.encode(), 
        hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(f"sha256={expected}", signature)
```

## Support

- **Interactive API Docs:** <https://api.hodos.ai/docs>
- **OpenAPI Spec:** <https://api.hodos.ai/openapi.json>
- **Support Email:** api-support@hodos.ai
- **Status Page:** <https://status.hodos.ai>