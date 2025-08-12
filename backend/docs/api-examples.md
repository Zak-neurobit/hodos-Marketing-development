# HODOS Marketing API Examples

## Quick Start Guide

### 1. Authentication

First, obtain your API token:

```bash
curl -X POST https://api.hodosmarketing.com/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "your@email.com",
    "password": "your_password"
  }'
```

Response:
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "user": {
    "id": 1,
    "email": "your@email.com",
    "role": "admin"
  }
}
```

### 2. Create a Multi-Channel Campaign

```python
import requests

headers = {
    "Authorization": "Bearer YOUR_TOKEN",
    "Content-Type": "application/json"
}

campaign_data = {
    "name": "Summer Sale 2024",
    "type": "multi_channel",
    "channels": ["google_ads", "facebook", "email", "instagram"],
    "budget": 10000,
    "start_date": "2024-06-01",
    "end_date": "2024-08-31",
    "target_audience": {
        "age_range": [25, 45],
        "interests": ["shopping", "fashion", "summer"],
        "locations": ["US", "CA", "UK"]
    },
    "goals": {
        "primary": "conversions",
        "secondary": ["brand_awareness", "engagement"]
    }
}

response = requests.post(
    "https://api.hodosmarketing.com/api/v1/campaigns",
    json=campaign_data,
    headers=headers
)

campaign = response.json()
print(f"Created campaign with ID: {campaign['id']}")
```

### 3. Generate AI Content

```javascript
const axios = require('axios');

async function generateContent() {
    const response = await axios.post(
        'https://api.hodosmarketing.com/api/v1/ai/generate/content',
        {
            campaign_id: 123,
            content_type: 'social_media_post',
            platform: 'instagram',
            tone: 'professional',
            keywords: ['summer', 'sale', 'fashion'],
            length: 'medium',
            include_hashtags: true,
            include_cta: true
        },
        {
            headers: {
                'Authorization': 'Bearer YOUR_TOKEN'
            }
        }
    );
    
    console.log('Generated content:', response.data.content);
    console.log('Variations:', response.data.variations);
}
```

### 4. Get ML Predictions

#### Conversion Prediction
```python
# Predict conversion probability for a customer
prediction_data = {
    "customer_id": 456,
    "campaign_data": {
        "channel": "email",
        "budget": 1000,
        "campaign_type": "promotional"
    }
}

response = requests.post(
    "https://api.hodosmarketing.com/api/v1/ml/predict/conversion",
    json=prediction_data,
    headers=headers
)

result = response.json()
print(f"Conversion probability: {result['conversion_probability']:.2%}")
print(f"Confidence: {result['confidence']}")
print("Key factors:", result['factors'])
```

#### Customer Lifetime Value Prediction
```python
# Predict customer lifetime value
ltv_response = requests.post(
    "https://api.hodosmarketing.com/api/v1/ml/predict/ltv",
    json={"customer_id": 456},
    headers=headers
)

ltv_data = ltv_response.json()
print(f"Predicted LTV: ${ltv_data['predicted_ltv']:,.2f}")
print(f"Confidence interval: ${ltv_data['confidence_interval']['lower']:,.2f} - ${ltv_data['confidence_interval']['upper']:,.2f}")
print(f"Customer segment: {ltv_data['ltv_segment']}")
```

#### Churn Risk Assessment
```python
# Check churn risk
churn_response = requests.post(
    "https://api.hodosmarketing.com/api/v1/ml/predict/churn",
    json={"customer_id": 456},
    headers=headers
)

churn_data = churn_response.json()
if churn_data['churn_risk'] == 'high':
    print(f"⚠️ High churn risk: {churn_data['churn_probability']:.2%}")
    print("Recommended retention actions:")
    for action in churn_data['retention_actions']:
        print(f"  - {action}")
```

### 5. Optimize Budget Allocation

```python
# Get AI-powered budget recommendations
optimization_request = {
    "total_budget": 50000,
    "channels": ["google_ads", "facebook", "linkedin", "email"],
    "constraints": {
        "min_per_channel": 1000,
        "max_per_channel": 20000,
        "required_channels": ["email"]  # Must include email
    }
}

response = requests.post(
    "https://api.hodosmarketing.com/api/v1/ml/optimize/budget",
    json=optimization_request,
    headers=headers
)

optimization = response.json()

print("Optimal Budget Allocation:")
for channel, data in optimization['allocations'].items():
    print(f"  {channel}: ${data['budget']:,.2f} ({data['percentage']:.1%})")

print(f"\nExpected Performance:")
print(f"  Total Revenue: ${optimization['expected_performance']['total_revenue']:,.2f}")
print(f"  ROI: {optimization['expected_performance']['total_roi']:.2f}x")
print(f"  Conversions: {optimization['expected_performance']['total_conversions']:,}")
```

### 6. Real-time Analytics

```javascript
// Get campaign performance dashboard
async function getCampaignAnalytics(campaignId) {
    const response = await axios.get(
        `https://api.hodosmarketing.com/api/v1/analytics/campaigns/${campaignId}/dashboard`,
        {
            headers: { 'Authorization': 'Bearer YOUR_TOKEN' },
            params: {
                date_range: '7d',
                metrics: ['impressions', 'clicks', 'conversions', 'revenue', 'roi'],
                group_by: 'channel'
            }
        }
    );
    
    const analytics = response.data;
    
    // Display key metrics
    console.log('Campaign Performance:');
    console.log(`Total Spend: $${analytics.total_spend.toLocaleString()}`);
    console.log(`Total Revenue: $${analytics.total_revenue.toLocaleString()}`);
    console.log(`ROI: ${analytics.roi.toFixed(2)}x`);
    
    // Channel breakdown
    console.log('\nChannel Performance:');
    analytics.channel_breakdown.forEach(channel => {
        console.log(`${channel.name}:`);
        console.log(`  - Spend: $${channel.spend.toLocaleString()}`);
        console.log(`  - Revenue: $${channel.revenue.toLocaleString()}`);
        console.log(`  - Conversions: ${channel.conversions}`);
        console.log(`  - CPA: $${channel.cpa.toFixed(2)}`);
    });
}
```

### 7. Webhook Integration

```python
# Subscribe to campaign events
webhook_subscription = {
    "event_type": "conversion.tracked",
    "endpoint_url": "https://your-domain.com/webhooks/conversions",
    "secret": "your_webhook_secret"
}

response = requests.post(
    "https://api.hodosmarketing.com/api/docs/webhooks/subscribe",
    json=webhook_subscription,
    headers=headers
)

print(f"Webhook subscribed: {response.json()['subscription_id']}")

# Example webhook handler (Flask)
from flask import Flask, request
import hmac
import hashlib

app = Flask(__name__)

@app.route('/webhooks/conversions', methods=['POST'])
def handle_conversion_webhook():
    # Verify webhook signature
    signature = request.headers.get('X-Webhook-Signature')
    expected_signature = hmac.new(
        b'your_webhook_secret',
        request.data,
        hashlib.sha256
    ).hexdigest()
    
    if signature != expected_signature:
        return 'Unauthorized', 401
    
    # Process conversion event
    event = request.json
    print(f"Conversion tracked: Customer {event['customer_id']} "
          f"converted with value ${event['value']}")
    
    # Trigger follow-up actions
    # e.g., send thank you email, update CRM, etc.
    
    return 'OK', 200
```

### 8. Batch Operations

```python
# Make multiple predictions in one request
batch_predictions = {
    "predictions": [
        {
            "type": "conversion",
            "customer_id": 123,
            "campaign_data": {"channel": "email"}
        },
        {
            "type": "ltv",
            "customer_id": 456
        },
        {
            "type": "churn",
            "customer_id": 789
        }
    ]
}

response = requests.post(
    "https://api.hodosmarketing.com/api/v1/ml/predict/batch",
    json=batch_predictions,
    headers=headers
)

results = response.json()['predictions']
for i, result in enumerate(results):
    print(f"Prediction {i+1}: {result}")
```

### 9. Advanced Campaign Automation

```python
# Create an automated campaign with ML optimization
automation_campaign = {
    "name": "Smart Retention Campaign",
    "type": "automated",
    "trigger": {
        "type": "ml_prediction",
        "condition": "churn_probability > 0.7"
    },
    "channels": ["email", "sms", "push"],
    "content_generation": {
        "use_ai": True,
        "personalization_level": "high",
        "tone": "empathetic"
    },
    "budget_optimization": {
        "mode": "dynamic",
        "optimize_for": "retention",
        "min_budget": 50,
        "max_budget": 500  # Per customer
    },
    "schedule": {
        "frequency": "triggered",
        "max_contacts_per_customer": 3,
        "cool_down_days": 7
    }
}

response = requests.post(
    "https://api.hodosmarketing.com/api/v1/marketing-automation/campaigns",
    json=automation_campaign,
    headers=headers
)

print(f"Created automation: {response.json()['id']}")
```

## Error Handling

Always implement proper error handling:

```python
try:
    response = requests.post(
        "https://api.hodosmarketing.com/api/v1/campaigns",
        json=campaign_data,
        headers=headers
    )
    response.raise_for_status()
    result = response.json()
except requests.exceptions.HTTPError as e:
    if e.response.status_code == 400:
        errors = e.response.json()['detail']
        print("Validation errors:", errors)
    elif e.response.status_code == 401:
        print("Authentication failed. Please check your token.")
    elif e.response.status_code == 429:
        print("Rate limit exceeded. Please wait before retrying.")
    else:
        print(f"API error: {e}")
except requests.exceptions.RequestException as e:
    print(f"Network error: {e}")
```

## Rate Limiting

The API implements rate limiting based on your subscription tier:

- **Standard**: 100 requests per minute
- **Pro**: 500 requests per minute  
- **Enterprise**: Unlimited

Rate limit information is included in response headers:
- `X-RateLimit-Limit`: Your rate limit
- `X-RateLimit-Remaining`: Requests remaining
- `X-RateLimit-Reset`: Unix timestamp when limit resets

## SDK Usage

### Python SDK
```python
from hodos import HODOSClient

client = HODOSClient(api_key="YOUR_API_KEY")

# Create campaign
campaign = client.create_campaign({
    "name": "Q4 Campaign",
    "channels": ["google_ads", "facebook"],
    "budget": 25000
})

# Get predictions
insights = client.get_customer_insights(customer_id=123)
```

### JavaScript SDK
```javascript
import HODOSClient from '@hodos/marketing-sdk';

const client = new HODOSClient('YOUR_API_KEY');

// Async/await syntax
const campaign = await client.createCampaign({
    name: 'Q4 Campaign',
    channels: ['google_ads', 'facebook'],
    budget: 25000
});

// Promise syntax
client.predictConversion(123)
    .then(prediction => {
        console.log('Conversion probability:', prediction.conversionProbability);
    })
    .catch(error => {
        console.error('Prediction failed:', error);
    });
```

## Best Practices

1. **Use Batch Endpoints**: When making multiple related requests, use batch endpoints to reduce API calls.

2. **Cache Predictions**: ML predictions can be cached for a short period (5-15 minutes) for unchanged data.

3. **Implement Webhooks**: Use webhooks for real-time updates instead of polling.

4. **Handle Pagination**: For list endpoints, always handle pagination:
   ```python
   all_campaigns = []
   skip = 0
   limit = 100
   
   while True:
       response = client.list_campaigns(skip=skip, limit=limit)
       campaigns = response['items']
       all_campaigns.extend(campaigns)
       
       if len(campaigns) < limit:
           break
       skip += limit
   ```

5. **Use Appropriate Timeouts**: Set reasonable timeouts for API calls:
   ```python
   response = requests.post(url, json=data, headers=headers, timeout=30)
   ```

6. **Log API Interactions**: Always log API requests and responses for debugging:
   ```python
   import logging
   
   logging.info(f"API Request: POST {url}")
   logging.debug(f"Request body: {json.dumps(data)}")
   logging.info(f"API Response: {response.status_code}")
   ```

## Support

- **Documentation**: https://docs.hodosmarketing.com
- **API Status**: https://status.hodosmarketing.com
- **Support Email**: support@hodosmarketing.com
- **Developer Forum**: https://forum.hodosmarketing.com