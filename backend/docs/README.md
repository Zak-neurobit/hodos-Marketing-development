# HODOS Marketing Platform API Documentation

## Overview

The HODOS Marketing Platform provides a comprehensive REST API for managing multi-channel marketing campaigns with AI-powered optimization and predictive analytics.

## Documentation Resources

### Interactive Documentation
- **Swagger UI**: [https://api.hodosmarketing.com/docs](https://api.hodosmarketing.com/docs)
- **ReDoc**: [https://api.hodosmarketing.com/redoc](https://api.hodosmarketing.com/redoc)
- **Developer Portal**: [https://api.hodosmarketing.com/api/docs](https://api.hodosmarketing.com/api/docs)

### API Specifications
- **OpenAPI 3.0 Spec**: [Download JSON](https://api.hodosmarketing.com/api/docs/openapi.json)
- **Postman Collection**: [Download](https://api.hodosmarketing.com/api/docs/postman)

### SDKs and Libraries
- **Python SDK**: [Download](https://api.hodosmarketing.com/api/docs/sdk/python)
- **JavaScript SDK**: [Download](https://api.hodosmarketing.com/api/docs/sdk/javascript)
- **TypeScript SDK**: [Download](https://api.hodosmarketing.com/api/docs/sdk/typescript)

## Key Features

### 🤖 AI-Powered Marketing
- **CrewAI Agents**: Autonomous agents for content creation, optimization, and campaign management
- **Content Generation**: AI-powered content for all channels (social, email, ads, blogs)
- **Smart Optimization**: Automatic A/B testing and performance optimization

### 📊 Predictive Analytics
- **Conversion Prediction**: ML models predict customer conversion probability
- **CTR Optimization**: Deep learning models for click-through rate prediction
- **LTV Forecasting**: LSTM-based customer lifetime value prediction
- **Churn Prevention**: Gradient boosting models identify at-risk customers

### 🎯 Multi-Channel Support
- Google Ads (Search, Display, YouTube)
- Facebook & Instagram
- LinkedIn Ads
- TikTok Ads
- Twitter/X Ads
- Email Marketing
- SMS Campaigns
- WhatsApp Business
- Snapchat Ads
- Reddit Ads
- Pinterest Ads
- Spotify Ads
- Podcast Advertising
- Voice/Audio Ads
- Push Notifications

### 🔄 Marketing Automation
- Trigger-based campaigns
- Customer journey mapping
- Dynamic content personalization
- Automated budget optimization
- Real-time performance adjustments

## Getting Started

### 1. Authentication

All API requests require authentication using JWT tokens.

```bash
# Get your access token
curl -X POST https://api.hodosmarketing.com/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "your@email.com", "password": "your_password"}'
```

Include the token in all subsequent requests:
```bash
-H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

### 2. Your First Campaign

Create a multi-channel campaign:

```python
import requests

headers = {"Authorization": "Bearer YOUR_TOKEN"}

campaign = {
    "name": "Product Launch 2024",
    "type": "multi_channel",
    "channels": ["google_ads", "facebook", "email"],
    "budget": 10000,
    "target_audience": {
        "demographics": {"age_range": [25, 45]},
        "interests": ["technology", "innovation"]
    }
}

response = requests.post(
    "https://api.hodosmarketing.com/api/v1/campaigns",
    json=campaign,
    headers=headers
)
```

### 3. Generate AI Content

Let CrewAI agents create your marketing content:

```javascript
const response = await fetch('/api/v1/ai/generate/content', {
    method: 'POST',
    headers: {
        'Authorization': 'Bearer YOUR_TOKEN',
        'Content-Type': 'application/json'
    },
    body: JSON.stringify({
        campaign_id: 123,
        content_type: 'email',
        tone: 'professional',
        call_to_action: 'Sign up for early access'
    })
});
```

### 4. Get ML Predictions

Use predictive analytics to optimize campaigns:

```python
# Predict conversion probability
conversion_pred = requests.post(
    "https://api.hodosmarketing.com/api/v1/ml/predict/conversion",
    json={"customer_id": 456, "campaign_id": 123},
    headers=headers
).json()

print(f"Conversion probability: {conversion_pred['conversion_probability']:.2%}")
```

## API Endpoints

### Authentication & Users
- `POST /api/v1/auth/login` - Login
- `POST /api/v1/auth/register` - Register
- `POST /api/v1/auth/refresh` - Refresh token
- `GET /api/v1/auth/me` - Get current user

### Campaigns
- `GET /api/v1/campaigns` - List campaigns
- `POST /api/v1/campaigns` - Create campaign
- `GET /api/v1/campaigns/{id}` - Get campaign
- `PUT /api/v1/campaigns/{id}` - Update campaign
- `DELETE /api/v1/campaigns/{id}` - Delete campaign
- `POST /api/v1/campaigns/{id}/launch` - Launch campaign
- `POST /api/v1/campaigns/{id}/pause` - Pause campaign

### AI Content Generation
- `POST /api/v1/ai/generate/content` - Generate content
- `POST /api/v1/ai/generate/images` - Generate images
- `POST /api/v1/ai/generate/videos` - Generate videos
- `POST /api/v1/ai/optimize/content` - Optimize existing content
- `GET /api/v1/ai/agents` - List available AI agents

### ML Predictions
- `POST /api/v1/ml/predict/conversion` - Conversion prediction
- `POST /api/v1/ml/predict/ctr` - CTR prediction
- `POST /api/v1/ml/predict/ltv` - LTV prediction
- `POST /api/v1/ml/predict/churn` - Churn prediction
- `POST /api/v1/ml/optimize/budget` - Budget optimization
- `POST /api/v1/ml/predict/batch` - Batch predictions

### Analytics
- `GET /api/v1/analytics/dashboard` - Analytics dashboard
- `GET /api/v1/analytics/campaigns/{id}` - Campaign analytics
- `GET /api/v1/analytics/channels` - Channel performance
- `GET /api/v1/analytics/customers/{id}` - Customer analytics
- `POST /api/v1/analytics/export` - Export analytics data

### Platform Integrations
- `GET /api/v1/platforms` - List connected platforms
- `POST /api/v1/platforms/connect` - Connect platform
- `DELETE /api/v1/platforms/{platform}` - Disconnect platform
- `GET /api/v1/platforms/{platform}/accounts` - List platform accounts

## Rate Limiting

API rate limits are based on your subscription:

| Tier | Rate Limit | Burst Limit |
|------|------------|-------------|
| Free | 10 req/min | 20 req |
| Standard | 100 req/min | 200 req |
| Pro | 500 req/min | 1000 req |
| Enterprise | Unlimited | Unlimited |

Rate limit headers:
- `X-RateLimit-Limit`: Your rate limit
- `X-RateLimit-Remaining`: Requests remaining
- `X-RateLimit-Reset`: Reset timestamp

## Webhooks

Subscribe to real-time events:

### Available Events
- `campaign.created`
- `campaign.launched`
- `campaign.completed`
- `conversion.tracked`
- `budget.depleted`
- `ml.prediction`
- `content.generated`
- `alert.triggered`

### Webhook Security
All webhooks include HMAC-SHA256 signatures in the `X-Webhook-Signature` header.

## Error Handling

The API uses standard HTTP status codes:

| Status | Meaning |
|--------|---------|
| 200 | Success |
| 201 | Created |
| 400 | Bad Request - Invalid parameters |
| 401 | Unauthorized - Invalid token |
| 403 | Forbidden - Insufficient permissions |
| 404 | Not Found |
| 429 | Too Many Requests - Rate limited |
| 500 | Internal Server Error |

Error Response Format:
```json
{
    "detail": "Validation error",
    "errors": [
        {
            "loc": ["body", "budget"],
            "msg": "Budget must be positive",
            "type": "value_error"
        }
    ]
}
```

## Best Practices

1. **Use HTTPS**: Always use HTTPS for API requests
2. **Handle Errors**: Implement proper error handling and retries
3. **Cache Responses**: Cache appropriate responses to reduce API calls
4. **Batch Requests**: Use batch endpoints when possible
5. **Webhook Validation**: Always validate webhook signatures
6. **Token Management**: Implement token refresh logic

## API Versioning

The API uses URL versioning:
- Current version: `v1`
- Base URL: `https://api.hodosmarketing.com/api/v1`

Breaking changes will result in a new API version.

## Support

- **Documentation**: https://docs.hodosmarketing.com
- **API Status**: https://status.hodosmarketing.com
- **Support**: support@hodosmarketing.com
- **GitHub**: https://github.com/hodos-marketing

## Changelog

### v1.0.0 (2024-01-15)
- Initial public release
- Multi-channel campaign support
- AI content generation with CrewAI
- ML predictions (conversion, CTR, LTV, churn)
- 15+ platform integrations
- Real-time analytics
- Webhook support

### v0.9.0 (2023-12-01)
- Beta release
- Core campaign management
- Basic AI features
- Initial ML models