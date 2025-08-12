# HODOS Marketing Platform - API Documentation

## Base URL
```
Production: https://api.hodos.marketing
Development: http://localhost:8000
```

## Authentication
All API requests require JWT authentication unless specified otherwise.

### Headers
```
Authorization: Bearer <jwt_token>
Content-Type: application/json
```

## Core Endpoints

### Authentication
- `POST /api/v1/auth/register` - User registration
- `POST /api/v1/auth/login` - User login
- `POST /api/v1/auth/refresh` - Refresh access token
- `POST /api/v1/auth/logout` - Logout user
- `POST /api/v1/auth/password-reset` - Request password reset
- `POST /api/v1/auth/password-reset/confirm` - Confirm password reset

### Workspaces
- `GET /api/v1/workspaces` - List user workspaces
- `POST /api/v1/workspaces` - Create workspace
- `GET /api/v1/workspaces/{id}` - Get workspace details
- `PUT /api/v1/workspaces/{id}` - Update workspace
- `DELETE /api/v1/workspaces/{id}` - Delete workspace
- `POST /api/v1/workspaces/{id}/invite` - Invite team member

### Campaigns
- `GET /api/v1/campaigns` - List campaigns
- `POST /api/v1/campaigns` - Create campaign
- `GET /api/v1/campaigns/{id}` - Get campaign details
- `PUT /api/v1/campaigns/{id}` - Update campaign
- `DELETE /api/v1/campaigns/{id}` - Delete campaign
- `POST /api/v1/campaigns/{id}/pause` - Pause campaign
- `POST /api/v1/campaigns/{id}/resume` - Resume campaign

## Platform-Specific Endpoints

### Facebook Ads
- `POST /api/v1/facebook/auth/url` - Get OAuth URL
- `POST /api/v1/facebook/auth/callback` - Handle OAuth callback
- `GET /api/v1/facebook/accounts` - List ad accounts
- `POST /api/v1/facebook/campaigns` - Create campaign
- `GET /api/v1/facebook/campaigns/{id}/metrics` - Get metrics
- `GET /api/v1/facebook/audiences` - Get saved audiences
- `POST /api/v1/facebook/audiences` - Create custom audience

### Google Ads
- `POST /api/v1/google/auth/url` - Get OAuth URL
- `POST /api/v1/google/auth/callback` - Handle OAuth callback
- `GET /api/v1/google/accounts` - List Google Ads accounts
- `POST /api/v1/google/campaigns` - Create campaign
- `GET /api/v1/google/campaigns/{id}/metrics` - Get metrics
- `GET /api/v1/google/keywords/suggestions` - Get keyword suggestions
- `POST /api/v1/google/keywords` - Add keywords to ad group

### TikTok Ads
- `POST /api/v1/tiktok/auth/url` - Get OAuth URL
- `POST /api/v1/tiktok/auth/callback` - Handle OAuth callback
- `GET /api/v1/tiktok/accounts` - List advertiser accounts
- `POST /api/v1/tiktok/campaigns` - Create campaign
- `POST /api/v1/tiktok/campaigns/{id}/ad-groups` - Create ad group
- `GET /api/v1/tiktok/campaigns/{id}/metrics` - Get metrics
- `GET /api/v1/tiktok/targeting/interests` - Get interest categories
- `GET /api/v1/tiktok/targeting/behaviors` - Get behaviors
- `POST /api/v1/tiktok/pixel` - Create tracking pixel

### LinkedIn Ads
- `POST /api/v1/linkedin/auth/url` - Get OAuth URL
- `POST /api/v1/linkedin/auth/callback` - Handle OAuth callback
- `GET /api/v1/linkedin/accounts` - List ad accounts
- `POST /api/v1/linkedin/campaigns` - Create campaign
- `POST /api/v1/linkedin/creatives` - Create ad creative
- `GET /api/v1/linkedin/campaigns/{id}/metrics` - Get metrics
- `GET /api/v1/linkedin/targeting/facets/{type}` - Get targeting options
- `POST /api/v1/linkedin/audience-insights` - Get audience insights
- `POST /api/v1/linkedin/conversions` - Create conversion tracking

### GoHighLevel CRM
- `POST /api/v1/ghl/contacts/sync` - Sync contact with GHL
- `GET /api/v1/ghl/contacts/{id}/activities` - Get contact activities
- `POST /api/v1/ghl/campaigns` - Create campaign
- `POST /api/v1/ghl/sms/send` - Send SMS through GHL
- `POST /api/v1/ghl/opportunities` - Create opportunity
- `PUT /api/v1/ghl/opportunities/{id}/stage` - Update opportunity stage
- `POST /api/v1/ghl/appointments` - Schedule appointment
- `POST /api/v1/ghl/workflows/trigger` - Trigger workflow
- `POST /api/v1/ghl/workflows/design` - Design workflow with AI
- `POST /api/v1/ghl/tasks` - Create task
- `POST /api/v1/ghl/contacts/{id}/notes` - Add note to contact
- `GET /api/v1/ghl/pipelines` - Get all pipelines
- `GET /api/v1/ghl/calendars` - Get all calendars
- `GET /api/v1/ghl/custom-fields` - Get custom fields
- `POST /api/v1/ghl/ai/nurture-sequence` - Create AI nurture sequence
- `POST /api/v1/ghl/ai/optimize-pipeline` - Optimize pipeline with AI
- `POST /api/v1/ghl/ai/customer-journey` - Design customer journey
- `POST /api/v1/ghl/ai/appointment-optimization` - Optimize appointments

## AI & Content Generation

### AI Content
- `POST /api/v1/ai/generate/copy` - Generate ad copy
- `POST /api/v1/ai/generate/image` - Generate images with DALL-E 3
- `POST /api/v1/ai/generate/headlines` - Generate headlines
- `POST /api/v1/ai/analyze/competitor` - Analyze competitor ads
- `POST /api/v1/ai/optimize/copy` - Optimize existing copy

### AI Agents
- `GET /api/v1/agents` - List available agents
- `POST /api/v1/agents/{id}/execute` - Execute agent task
- `GET /api/v1/agents/{id}/status` - Get agent status
- `POST /api/v1/agents/collaborate` - Multi-agent collaboration

## Analytics & Reporting

### Analytics
- `GET /api/v1/analytics/overview` - Campaign overview
- `GET /api/v1/analytics/performance` - Performance metrics
- `GET /api/v1/analytics/attribution` - Attribution analysis
- `GET /api/v1/analytics/roi` - ROI calculations
- `POST /api/v1/analytics/export` - Export reports

### Real-time Data
- `WS /api/v1/ws` - WebSocket connection for real-time updates
  - Query params: `token`, `workspace_id`
  - Message types: `campaign_metrics`, `agent_status`, `notifications`

## Billing & Payments

### Stripe Integration
- `GET /api/v1/billing/plans` - List subscription plans
- `POST /api/v1/billing/subscribe` - Create subscription
- `PUT /api/v1/billing/subscription` - Update subscription
- `DELETE /api/v1/billing/subscription` - Cancel subscription
- `GET /api/v1/billing/invoices` - List invoices
- `GET /api/v1/billing/usage` - Get usage statistics

## Monitoring & System

### Health & Monitoring
- `GET /api/v1/monitoring/health` - Basic health check
- `GET /api/v1/monitoring/health/detailed` - Detailed health (admin)
- `GET /api/v1/monitoring/metrics` - Prometheus metrics (admin)
- `GET /api/v1/monitoring/status` - System status
- `GET /api/v1/monitoring/alerts` - Active alerts

## Rate Limits

- **Standard Users**: 1000 requests/hour
- **Premium Users**: 5000 requests/hour
- **Enterprise**: Unlimited

Rate limit headers:
```
X-RateLimit-Limit: 1000
X-RateLimit-Remaining: 999
X-RateLimit-Reset: 1640995200
```

## Error Responses

### Format
```json
{
  "error": {
    "code": "INVALID_REQUEST",
    "message": "The request was invalid",
    "details": {
      "field": "email",
      "issue": "Invalid email format"
    }
  }
}
```

### Common Error Codes
- `401` - Unauthorized
- `403` - Forbidden
- `404` - Not Found
- `422` - Validation Error
- `429` - Rate Limit Exceeded
- `500` - Internal Server Error

## Webhooks

Configure webhooks in your workspace settings to receive real-time events.

### Supported Events
- `campaign.created`
- `campaign.updated`
- `campaign.paused`
- `campaign.completed`
- `budget.exceeded`
- `ad.rejected`
- `conversion.tracked`

### Webhook Payload
```json
{
  "event": "campaign.updated",
  "timestamp": "2025-01-10T12:00:00Z",
  "data": {
    "campaign_id": "123",
    "workspace_id": "456",
    "changes": {}
  }
}
```

## SDK & Libraries

### Official SDKs
- Python: `pip install hodos-marketing`
- Node.js: `npm install @hodos/marketing-sdk`
- Go: `go get github.com/hodos/marketing-sdk-go`

### Example Usage (Python)
```python
from hodos_marketing import Client

client = Client(api_key="your_api_key")

# Create campaign
campaign = client.campaigns.create(
    workspace_id="workspace_123",
    name="Summer Sale",
    platform="facebook",
    budget=1000.0
)

# Get metrics
metrics = client.analytics.get_metrics(
    campaign_id=campaign.id,
    date_start="2025-01-01",
    date_end="2025-01-10"
)
```

## Support

- Documentation: https://docs.hodos.marketing
- API Status: https://status.hodos.marketing
- Support: api-support@hodos.marketing

---

© 2024-2025 HODOS Marketing. All Rights Reserved.