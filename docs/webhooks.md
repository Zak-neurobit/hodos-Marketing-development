# Webhook System Documentation

## Overview

The HODOS Marketing Platform provides a comprehensive webhook system that allows third-party applications to receive real-time notifications about events occurring within the platform. This enables seamless integration with external systems and automation workflows.

## Features

- **Real-time Event Notifications**: Receive instant updates when important events occur
- **Secure Delivery**: HMAC-SHA256 signature verification for webhook authenticity
- **Reliable Delivery**: Automatic retries with exponential backoff
- **Event Filtering**: Subscribe only to the events you need
- **Delivery Tracking**: Monitor webhook delivery status and history
- **Multiple Subscriptions**: Create multiple webhook endpoints for different purposes

## Event Categories

### Campaign Events
- `campaign.created` - New campaign created
- `campaign.updated` - Campaign settings modified
- `campaign.deleted` - Campaign removed
- `campaign.started` - Campaign activated
- `campaign.paused` - Campaign paused
- `campaign.completed` - Campaign ended

### Ad Events
- `ad.created` - New ad created
- `ad.updated` - Ad content or settings modified
- `ad.deleted` - Ad removed
- `ad.approved` - Ad approved by platform/network
- `ad.rejected` - Ad rejected with reasons

### Analytics Events
- `analytics.threshold_reached` - Metric threshold crossed
- `analytics.anomaly_detected` - Unusual activity detected
- `budget.exhausted` - Campaign budget depleted
- `conversion.milestone` - Conversion milestone achieved

### Lead Events
- `lead.created` - New lead captured
- `lead.qualified` - Lead marked as qualified
- `lead.converted` - Lead converted to customer

### Integration Events
- `integration.connected` - Third-party service connected
- `integration.disconnected` - Service disconnected
- `integration.error` - Integration error occurred

### Email Events
- `email.sent` - Marketing email sent
- `email.opened` - Email opened by recipient
- `email.clicked` - Link clicked in email
- `email.bounced` - Email delivery failed
- `email.unsubscribed` - Recipient unsubscribed

### Audio Ad Events
- `audio.ad_played` - Audio ad started playing
- `audio.ad_completed` - Audio ad played to completion
- `audio.ad_skipped` - Audio ad skipped by listener

## Getting Started

### 1. Create a Webhook Subscription

```http
POST /api/v1/webhooks/subscriptions
Authorization: Bearer YOUR_API_TOKEN
Content-Type: application/json

{
  "workspace_id": "your-workspace-id",
  "name": "My Webhook Endpoint",
  "url": "https://your-app.com/webhooks/hodos",
  "events": [
    "campaign.created",
    "campaign.updated",
    "lead.created"
  ],
  "headers": {
    "X-Custom-Header": "optional-custom-value"
  }
}
```

Response:
```json
{
  "id": "webhook-subscription-id",
  "name": "My Webhook Endpoint",
  "url": "https://your-app.com/webhooks/hodos",
  "events": ["campaign.created", "campaign.updated", "lead.created"],
  "secret": "whsec_1234567890abcdef",
  "status": "active",
  "created_at": "2024-01-15T10:00:00Z"
}
```

### 2. Store the Webhook Secret

Save the `secret` from the response - you'll need it to verify webhook signatures.

### 3. Implement Your Webhook Endpoint

Your webhook endpoint should:
1. Accept POST requests with JSON payload
2. Verify the webhook signature
3. Process the event
4. Return 200 OK within 30 seconds

Example implementation (Python/Flask):

```python
import hmac
import hashlib
from flask import Flask, request, jsonify

app = Flask(__name__)
WEBHOOK_SECRET = "whsec_1234567890abcdef"  # From subscription response

@app.route('/webhooks/hodos', methods=['POST'])
def handle_webhook():
    # Get signature from header
    signature = request.headers.get('X-HODOS-Signature')
    if not signature:
        return jsonify({"error": "Missing signature"}), 401
    
    # Verify signature
    payload = request.get_data(as_text=True)
    expected_sig = generate_signature(WEBHOOK_SECRET, payload)
    
    if not hmac.compare_digest(signature, expected_sig):
        return jsonify({"error": "Invalid signature"}), 401
    
    # Parse event
    event = request.get_json()
    event_type = event['event']
    
    # Process event based on type
    if event_type == 'campaign.created':
        handle_campaign_created(event['data'])
    elif event_type == 'lead.created':
        handle_lead_created(event['data'])
    # ... handle other events
    
    return jsonify({"status": "success"}), 200

def generate_signature(secret, payload):
    signature = hmac.new(
        secret.encode(),
        payload.encode(),
        hashlib.sha256
    ).hexdigest()
    return f"sha256={signature}"
```

## Webhook Payload Structure

All webhook payloads follow this structure:

```json
{
  "event": "campaign.created",
  "workspace_id": "workspace-uuid",
  "timestamp": "2024-01-15T10:30:00Z",
  "data": {
    // Event-specific data
  },
  "campaign_id": "campaign-uuid",  // Optional, if event is campaign-related
  "user_id": "user-uuid"           // Optional, if event is user-triggered
}
```

### Example Payloads

#### Campaign Created
```json
{
  "event": "campaign.created",
  "workspace_id": "ws_123",
  "timestamp": "2024-01-15T10:30:00Z",
  "data": {
    "campaign": {
      "id": "camp_456",
      "name": "Summer Sale 2024",
      "platform": "facebook",
      "status": "draft",
      "budget": 5000,
      "start_date": "2024-06-01",
      "end_date": "2024-08-31"
    },
    "ai_insights": {
      "predicted_performance": "high",
      "optimization_suggestions": [...]
    }
  }
}
```

#### Lead Created
```json
{
  "event": "lead.created",
  "workspace_id": "ws_123",
  "timestamp": "2024-01-15T10:30:00Z",
  "campaign_id": "camp_456",
  "data": {
    "lead": {
      "id": "lead_789",
      "source": "facebook_form",
      "campaign_id": "camp_456",
      "contact": {
        "name": "John Doe",
        "email": "john@example.com",
        "phone": "+1234567890"
      },
      "metadata": {
        "form_id": "form_123",
        "utm_source": "facebook",
        "utm_campaign": "summer_sale"
      }
    }
  }
}
```

#### Analytics Anomaly Detected
```json
{
  "event": "analytics.anomaly_detected",
  "workspace_id": "ws_123",
  "timestamp": "2024-01-15T10:30:00Z",
  "campaign_id": "camp_456",
  "data": {
    "metrics": {
      "impressions": 50000,
      "clicks": 500,
      "ctr": 1.0
    },
    "anomaly": {
      "metric": "ctr",
      "expected_range": [2.5, 3.5],
      "actual_value": 1.0,
      "severity": "high",
      "ai_analysis": "CTR is 66% below expected range. Possible causes: poor ad creative, wrong audience targeting, or technical issues."
    }
  }
}
```

## Security

### Signature Verification

All webhooks include an `X-HODOS-Signature` header containing an HMAC-SHA256 signature of the payload. Always verify this signature to ensure the webhook is from HODOS.

Headers included with each webhook:
- `X-HODOS-Signature`: HMAC signature for verification
- `X-HODOS-Event`: Event type
- `X-HODOS-Delivery`: Unique delivery ID
- `X-HODOS-Timestamp`: Unix timestamp of the request

### IP Allowlisting

For additional security, you can restrict webhook deliveries to HODOS IP addresses:
- Production: `api.hodos.com` (52.89.214.238, 34.212.75.30)
- Please check our status page for the most current IP list

## Delivery & Retries

### Delivery Requirements
- Your endpoint must return a 2xx status code within 30 seconds
- Response body is optional but logged for debugging
- Redirects (3xx) are followed (up to 5 hops)

### Retry Policy
Failed deliveries are retried with exponential backoff:
1. First retry: 1 minute
2. Second retry: 5 minutes
3. Third retry: 15 minutes
4. Fourth retry: 1 hour
5. Fifth retry: 2 hours

After 5 failed attempts, the delivery is marked as failed.

### Subscription Suspension
Subscriptions are automatically suspended after 10 consecutive failures. You can reactivate them via the API once issues are resolved.

## API Endpoints

### List Webhook Events
```http
GET /api/v1/webhooks/events
```

### Create Subscription
```http
POST /api/v1/webhooks/subscriptions
```

### List Subscriptions
```http
GET /api/v1/webhooks/subscriptions?workspace_id={workspace_id}
```

### Get Subscription
```http
GET /api/v1/webhooks/subscriptions/{subscription_id}?workspace_id={workspace_id}
```

### Update Subscription
```http
PUT /api/v1/webhooks/subscriptions/{subscription_id}?workspace_id={workspace_id}
```

### Delete Subscription
```http
DELETE /api/v1/webhooks/subscriptions/{subscription_id}?workspace_id={workspace_id}
```

### List Deliveries
```http
GET /api/v1/webhooks/deliveries?subscription_id={subscription_id}&workspace_id={workspace_id}
```

### Get Delivery Details
```http
GET /api/v1/webhooks/deliveries/{delivery_id}?workspace_id={workspace_id}
```

### Retry Failed Delivery
```http
POST /api/v1/webhooks/deliveries/{delivery_id}/retry?workspace_id={workspace_id}
```

### Test Webhook
```http
POST /api/v1/webhooks/test
{
  "subscription_id": "sub_123",
  "workspace_id": "ws_123",
  "event": "integration.connected",
  "payload": {
    "test": true,
    "custom_data": "optional"
  }
}
```

### Get Statistics
```http
GET /api/v1/webhooks/statistics/{workspace_id}?subscription_id={optional}
```

## Best Practices

1. **Idempotency**: Design your webhook handler to be idempotent - the same event might be delivered multiple times
2. **Async Processing**: Process webhooks asynchronously to return 200 OK quickly
3. **Error Handling**: Log errors but return 200 OK to prevent unnecessary retries
4. **Security**: Always verify signatures and use HTTPS endpoints
5. **Monitoring**: Monitor your webhook endpoint availability and processing time

## Troubleshooting

### Common Issues

1. **Webhook not receiving events**
   - Check subscription status (must be "active")
   - Verify event types in subscription match actual events
   - Check workspace_id is correct
   - Test with the test endpoint

2. **Signature verification failing**
   - Ensure you're using the raw request body (not parsed JSON)
   - Check you're using the correct secret
   - Verify header name is exactly `X-HODOS-Signature`

3. **Webhooks timing out**
   - Return 200 OK immediately and process asynchronously
   - Check for slow database queries or API calls
   - Increase timeout handling on your end

4. **High failure rate**
   - Check your endpoint availability
   - Monitor response times
   - Review error logs in delivery history

## Rate Limits

- Maximum 100 webhook subscriptions per workspace
- Maximum 10,000 webhook deliveries per hour per workspace
- Payload size limit: 512KB

## Support

For webhook-related issues:
1. Check delivery history for error messages
2. Use the test endpoint to debug
3. Contact support with delivery IDs for investigation

## Changelog

### v1.0.0 (2024-01-15)
- Initial webhook system release
- Support for all major event types
- HMAC signature verification
- Automatic retry with exponential backoff
- Comprehensive delivery tracking