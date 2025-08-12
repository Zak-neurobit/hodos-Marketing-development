# Rate Limiting & Usage Analytics Documentation

## Overview

The HODOS Marketing Platform implements sophisticated rate limiting and usage analytics to ensure fair resource allocation, prevent abuse, and provide insights into API usage patterns.

## Rate Limiting

### Features

- **Multiple Strategies**: Fixed window, sliding window, token bucket, and adaptive strategies
- **Tiered Limits**: Different limits based on subscription tier
- **Endpoint-Specific Costs**: AI and ML endpoints consume more quota
- **Concurrent Request Limits**: Prevent resource exhaustion
- **Real-time Headers**: Clear feedback on rate limit status

### Tiers and Limits

#### Free Tier
- 60 requests per minute
- 1,000 requests per hour
- 10,000 requests per day
- 5 concurrent requests
- 50 AI requests per hour
- 100 webhook deliveries per hour

#### Starter Tier
- 120 requests per minute
- 5,000 requests per hour
- 50,000 requests per day
- 10 concurrent requests
- 200 AI requests per hour
- 500 webhook deliveries per hour

#### Professional Tier
- 300 requests per minute
- 15,000 requests per hour
- 150,000 requests per day
- 25 concurrent requests
- 1,000 AI requests per hour
- 2,000 webhook deliveries per hour

#### Enterprise Tier
- 1,000 requests per minute
- 50,000 requests per hour
- 500,000 requests per day
- 100 concurrent requests
- 5,000 AI requests per hour
- 10,000 webhook deliveries per hour

#### Custom Tier
- Negotiated limits based on specific needs
- Contact sales for custom arrangements

### Endpoint Costs

Some endpoints consume more of your rate limit quota:

| Endpoint Pattern | Cost Multiplier | Description |
|-----------------|-----------------|-------------|
| `/api/v1/ai/*` | 5x | AI content generation |
| `/api/v1/ml/*` | 3x | Machine learning predictions |
| `/api/v1/analytics/*` | 2x | Analytics queries |
| `/api/v1/webhooks/test` | 0x | Free endpoint for testing |
| All others | 1x | Standard cost |

### Rate Limit Headers

Every API response includes rate limit information:

```
X-RateLimit-Limit: 1000          # Your limit for this window
X-RateLimit-Remaining: 750       # Requests remaining
X-RateLimit-Reset: 1642435200    # Unix timestamp when limit resets
X-RateLimit-Cost: 1              # Cost of this request
```

When rate limited, you'll also receive:

```
HTTP/1.1 429 Too Many Requests
Retry-After: 60                  # Seconds to wait before retry
X-RateLimit-Limit: 1000
X-RateLimit-Remaining: 0
X-RateLimit-Reset: 1642435200
```

### Authentication Methods

Rate limits are applied based on:

1. **API Key**: If `X-API-Key` header is present
2. **JWT Token**: If `Authorization: Bearer` header is present
3. **IP Address**: For unauthenticated requests (most restrictive)

### Example: Checking Your Rate Limits

```http
GET /api/v1/usage/rate-limits
Authorization: Bearer YOUR_JWT_TOKEN
```

Response:
```json
{
  "user_id": "user_123",
  "tier": "professional",
  "limits": {
    "tier": "professional",
    "limits": {
      "requests_per_minute": 300,
      "requests_per_hour": 15000,
      "requests_per_day": 150000,
      "burst_size": 50,
      "concurrent_requests": 25,
      "ai_requests_per_hour": 1000,
      "webhook_deliveries_per_hour": 2000
    },
    "current_usage": {
      "minute": {
        "used": 45,
        "limit": 300,
        "remaining": 255,
        "reset_at": 1642435260
      },
      "hour": {
        "used": 892,
        "limit": 15000,
        "remaining": 14108,
        "reset_at": 1642438800
      },
      "day": {
        "used": 12453,
        "limit": 150000,
        "remaining": 137547,
        "reset_at": 1642464000
      },
      "concurrent": {
        "current": 3,
        "limit": 25
      }
    }
  },
  "analytics": {
    "period": "day",
    "usage": {
      "total_requests": 12453,
      "total_cost": 15234,
      "average_requests_per_day": 12453,
      "average_cost_per_day": 15234
    },
    "endpoints": {
      "/api/v1/campaigns": 4521,
      "/api/v1/analytics": 3422,
      "/api/v1/ai/content": 1502
    },
    "trends": {
      "direction": "up",
      "percentage": 23.5
    }
  }
}
```

## Usage Analytics

### Metrics Tracked

The platform tracks various usage metrics:

- **api_calls**: Total API requests
- **ai_requests**: AI-powered endpoints usage
- **ml_predictions**: Machine learning model predictions
- **webhook_deliveries**: Webhook events delivered
- **storage_bytes**: Storage consumed
- **bandwidth_bytes**: Data transfer
- **compute_seconds**: Compute time used
- **campaigns_active**: Active campaigns
- **emails_sent**: Marketing emails sent
- **sms_sent**: SMS messages sent

### Usage Summary

Get a comprehensive summary of your usage:

```http
GET /api/v1/usage/summary/{workspace_id}?period=daily&start_date=2024-01-01&end_date=2024-01-31
Authorization: Bearer YOUR_JWT_TOKEN
```

Response:
```json
{
  "workspace_id": "ws_123",
  "period": "daily",
  "start_date": "2024-01-01T00:00:00Z",
  "end_date": "2024-01-31T23:59:59Z",
  "metrics": {
    "api_calls": {
      "total": 325420,
      "count": 31,
      "average": 10497.4,
      "peak": 18234,
      "data": [
        {
          "timestamp": "2024-01-01T00:00:00Z",
          "value": 8453,
          "count": 1
        }
        // ... more daily data
      ]
    },
    "ai_requests": {
      "total": 12453,
      "count": 31,
      "average": 401.7,
      "peak": 823
    }
    // ... more metrics
  },
  "insights": [
    {
      "type": "pattern",
      "title": "Weekend Usage Drop",
      "description": "API usage drops 65% on weekends",
      "severity": "info",
      "recommendations": [
        "Consider scheduling batch operations on weekends",
        "Leverage lower weekend traffic for maintenance"
      ]
    }
  ]
}
```

### Usage Trends

Analyze trends for specific metrics:

```http
GET /api/v1/usage/trends/{workspace_id}?metric=api_calls&period=daily&lookback_days=30
Authorization: Bearer YOUR_JWT_TOKEN
```

Response:
```json
{
  "metric": "api_calls",
  "period": "daily",
  "trend": "increasing",
  "change_percentage": 34.2,
  "current_value": 18234,
  "average_value": 12453,
  "peak_value": 21345,
  "forecast": [
    {
      "timestamp": "2024-02-01T00:00:00Z",
      "value": 19234,
      "confidence_low": 17234,
      "confidence_high": 21234
    }
    // ... 7 days forecast
  ]
}
```

### Usage Breakdown

Get detailed breakdown by various dimensions:

```http
GET /api/v1/usage/breakdown/{workspace_id}?group_by=endpoint&limit=10
Authorization: Bearer YOUR_JWT_TOKEN
```

Response:
```json
{
  "group_by": "endpoint",
  "period": "daily",
  "data": [
    {
      "name": "/api/v1/campaigns",
      "value": 45234,
      "percentage": 35.2
    },
    {
      "name": "/api/v1/analytics",
      "value": 32123,
      "percentage": 25.0
    },
    {
      "name": "/api/v1/ai/content",
      "value": 18234,
      "percentage": 14.2
    }
    // ... more endpoints
  ]
}
```

### Usage Alerts

Get proactive alerts about usage patterns:

```http
GET /api/v1/usage/alerts/{workspace_id}
Authorization: Bearer YOUR_JWT_TOKEN
```

Response:
```json
{
  "workspace_id": "ws_123",
  "alerts": [
    {
      "type": "quota",
      "severity": "warning",
      "title": "AI Requests Quota Warning",
      "description": "Used 78.5% of monthly quota",
      "metric": "ai_requests",
      "current_usage": 7850,
      "quota": 10000,
      "percentage": 78.5
    },
    {
      "type": "spike",
      "severity": "warning",
      "title": "Unusual API Calls Spike Detected",
      "description": "Usage of 4523 is 234.5% above average",
      "metric": "api_calls",
      "timestamp": "2024-01-15T14:00:00Z",
      "value": 4523,
      "average": 1345
    }
  ],
  "total": 2,
  "timestamp": "2024-01-15T15:30:00Z"
}
```

### Export Usage Data

Export your usage data for external analysis:

```http
GET /api/v1/usage/export/{workspace_id}?format=csv&period=daily
Authorization: Bearer YOUR_JWT_TOKEN
```

Formats supported:
- **CSV**: Comma-separated values for spreadsheet analysis
- **JSON**: Structured data for programmatic processing

## Best Practices

### Rate Limit Management

1. **Implement Exponential Backoff**
   ```python
   import time
   import random
   
   def make_request_with_retry(url, max_retries=5):
       for attempt in range(max_retries):
           response = requests.get(url)
           
           if response.status_code != 429:
               return response
               
           # Exponential backoff with jitter
           wait_time = (2 ** attempt) + random.uniform(0, 1)
           time.sleep(wait_time)
       
       raise Exception("Max retries exceeded")
   ```

2. **Cache Responses**
   - Cache frequently accessed data
   - Use ETags for conditional requests
   - Implement client-side caching

3. **Batch Operations**
   - Combine multiple operations into single requests
   - Use bulk endpoints where available
   - Schedule non-urgent operations during off-peak hours

4. **Monitor Usage**
   - Set up alerts for approaching limits
   - Review usage patterns regularly
   - Optimize high-frequency endpoints

### Usage Optimization

1. **Identify Inefficiencies**
   - Review endpoint breakdown
   - Look for redundant calls
   - Optimize polling frequencies

2. **Use Webhooks**
   - Replace polling with webhooks
   - Reduce unnecessary API calls
   - Get real-time updates efficiently

3. **Implement Smart Caching**
   - Cache static data
   - Use appropriate TTLs
   - Invalidate cache intelligently

4. **Upgrade When Needed**
   - Monitor usage trends
   - Plan for growth
   - Upgrade tier before hitting limits

## Error Handling

### Rate Limit Errors

```json
{
  "error": "Rate limit exceeded",
  "message": "Too many requests. Please retry after some time.",
  "headers": {
    "X-RateLimit-Limit": "1000",
    "X-RateLimit-Remaining": "0",
    "X-RateLimit-Reset": "1642435200",
    "Retry-After": "60"
  }
}
```

### Common Issues

1. **Sudden 429 Errors**
   - Check if endpoint cost changed
   - Verify tier limits haven't been adjusted
   - Look for usage spikes

2. **Inconsistent Limits**
   - Ensure consistent authentication method
   - Check for multiple API keys
   - Verify workspace ownership

3. **Missing Headers**
   - Some proxies strip custom headers
   - Check middleware configuration
   - Use direct API access for testing

## Pricing Integration

Usage data directly integrates with billing:

1. **Overage Charges**
   - Automatically calculated from usage
   - Billed at end of billing cycle
   - Notifications sent at 80%, 90%, 100%

2. **Auto-Scaling**
   - Optional auto-upgrade when limits reached
   - Configurable thresholds
   - Prevents service interruption

3. **Usage Reports**
   - Monthly usage summaries
   - Cost breakdown by service
   - Optimization recommendations

## API Reference

### Endpoints

- `GET /api/v1/usage/summary/{workspace_id}` - Usage summary
- `GET /api/v1/usage/trends/{workspace_id}` - Usage trends
- `GET /api/v1/usage/breakdown/{workspace_id}` - Usage breakdown
- `GET /api/v1/usage/alerts/{workspace_id}` - Usage alerts
- `GET /api/v1/usage/export/{workspace_id}` - Export data
- `GET /api/v1/usage/rate-limits` - Current rate limits
- `GET /api/v1/usage/metrics` - List available metrics
- `GET /api/v1/usage/periods` - List aggregation periods

## Support

For rate limiting or usage analytics issues:

1. Check current limits and usage
2. Review usage patterns for anomalies
3. Contact support with specific timestamps and request IDs
4. Consider tier upgrade for consistent limit issues