# GoHighLevel (GHL) Integration Guide - HODOS Marketing Platform

**Last Updated: January 2025**

<div align="center">
  <img src="assets/logos/hodos-logo-transparent.png" alt="HODOS Marketing" width="200"/>
  
  # Complete GoHighLevel CRM Integration
  ### Automate Your Entire Customer Journey with AI
</div>

## 📋 Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Getting Started](#getting-started)
- [Authentication Setup](#authentication-setup)
- [Core Functionality](#core-functionality)
  - [Campaign Management](#campaign-management)
  - [Contact Management](#contact-management)
  - [Workflow Automation](#workflow-automation)
  - [Messaging & Communication](#messaging--communication)
  - [Pipeline & Opportunity Management](#pipeline--opportunity-management)
  - [Appointment Scheduling](#appointment-scheduling)
- [AI-Powered Features](#ai-powered-features)
- [Webhook Integration](#webhook-integration)
- [Best Practices](#best-practices)
- [Troubleshooting](#troubleshooting)

## 🚀 Overview

The HODOS Marketing Platform provides the most comprehensive GoHighLevel integration available, with **1,553 lines** of production-ready code that seamlessly connects your marketing campaigns with GHL's powerful CRM capabilities.

### Key Statistics
- **Service Code**: 1,553 lines of advanced integration
- **API Endpoints**: 30+ dedicated GHL endpoints
- **AI Agents**: 3 specialized GHL automation agents
- **Features**: SMS, Email, Workflows, Pipelines, Appointments, and more

## ✨ Features

### Core CRM Features
- ✅ **Contact Management**: Full two-way sync with custom fields
- ✅ **SMS Campaigns**: Bulk messaging with personalization
- ✅ **Email Marketing**: Advanced campaigns with AI content
- ✅ **Workflow Automation**: Visual workflow designer with triggers
- ✅ **Pipeline Management**: Deal tracking and optimization
- ✅ **Appointment Scheduling**: Calendar integration
- ✅ **Task Management**: Automated task creation
- ✅ **Multi-channel Communication**: SMS, Email, Voice

### AI-Powered Enhancements
- 🤖 **AI Workflow Designer**: Automatically creates optimal workflows
- 🤖 **Smart Nurture Sequences**: AI-generated follow-up campaigns
- 🤖 **Pipeline Optimization**: ML-based conversion improvement
- 🤖 **Customer Journey Mapping**: Intelligent path analysis
- 🤖 **Content Generation**: Personalized messages at scale

### Advanced Features
- 📊 **Real-time Analytics**: Campaign performance tracking
- 🔄 **Webhook Processing**: Instant updates and triggers
- 🏷️ **Smart Tagging**: Automatic contact categorization
- 📱 **Two-way Messaging**: Handle replies automatically
- 🎯 **Behavioral Targeting**: Segment based on actions
- 🔗 **Referral Automation**: Track and reward referrals

## 🏁 Getting Started

### Prerequisites
1. Active GoHighLevel account with API access
2. HODOS Marketing Platform account
3. API credentials from GHL

### Quick Setup

1. **Get GHL API Credentials**
   - Log into your GoHighLevel account
   - Navigate to Settings → API Keys
   - Generate a new API key
   - Copy your Location ID

2. **Configure HODOS Integration**
   ```bash
   # Add to your .env file
   GHL_API_KEY=your_ghl_api_key_here
   GHL_LOCATION_ID=your_location_id_here
   GHL_WEBHOOK_SECRET=your_webhook_secret_here
   ```

3. **Test Connection**
   ```bash
   curl -X POST https://api.hodos.marketing/api/v1/ghl/config/test \
     -H "Authorization: Bearer {your_hodos_token}" \
     -H "Content-Type: application/json"
   ```

## 🔐 Authentication Setup

### Step 1: API Configuration

```python
# backend/.env
GHL_API_KEY=ghl_api_1234567890abcdef
GHL_LOCATION_ID=loc_ABC123
GHL_WEBHOOK_SECRET=whsec_xyz789
```

### Step 2: Verify Configuration

```bash
# Test your GHL connection
curl -X GET https://api.hodos.marketing/api/v1/ghl/config/location \
  -H "Authorization: Bearer {token}"
```

**Expected Response:**
```json
{
  "location_id": "loc_ABC123",
  "name": "Your Business Name",
  "address": "123 Main St",
  "phone": "+1234567890",
  "email": "contact@yourbusiness.com",
  "timezone": "America/New_York",
  "features": ["sms", "email", "workflows", "pipelines"]
}
```

## 💼 Core Functionality

### Campaign Management

#### Create SMS Campaign
```bash
curl -X POST https://api.hodos.marketing/api/v1/ghl/campaigns \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Summer Sale SMS Campaign",
    "message": "🌞 Summer Sale! Get 25% off all products. Reply STOP to opt out.",
    "tags": ["summer-sale", "sms-campaign"],
    "schedule_time": "2025-06-01T10:00:00Z",
    "segment_filters": {
      "tags": ["customer", "active"],
      "custom_fields": {
        "last_purchase": {"operator": "greater_than", "value": "30_days_ago"}
      }
    }
  }'
```

#### Create Email Campaign
```bash
curl -X POST https://api.hodos.marketing/api/v1/ghl/email-campaigns \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Welcome Email Series",
    "subject": "Welcome to {{company_name}}!",
    "from_name": "John from HODOS",
    "from_email": "john@yourdomain.com",
    "html_content": "<h1>Welcome {{first_name}}!</h1><p>We are excited to have you...</p>",
    "tags": ["welcome-series", "new-customer"]
  }'
```

### Contact Management

#### Sync Contacts from GHL
```bash
curl -X POST https://api.hodos.marketing/api/v1/ghl/contacts/sync \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{
    "sync_mode": "full",
    "include_custom_fields": true,
    "tag_filter": ["customer", "lead"]
  }'
```

#### Create/Update Contact
```bash
curl -X POST https://api.hodos.marketing/api/v1/ghl/contacts \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "jane@example.com",
    "phone": "+1234567890",
    "firstName": "Jane",
    "lastName": "Doe",
    "tags": ["new-lead", "webinar-attendee"],
    "customFields": {
      "lead_source": "Facebook Ad",
      "interest_level": "High",
      "preferred_contact_method": "SMS"
    }
  }'
```

### Workflow Automation

#### Create AI-Designed Workflow
```bash
curl -X POST https://api.hodos.marketing/api/v1/ghl/workflows/design \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{
    "goal": "nurture_leads",
    "timeline": "14_days",
    "channels": ["sms", "email"],
    "business_type": "saas",
    "conversion_goal": "book_demo"
  }'
```

**AI-Generated Workflow Example:**
```json
{
  "workflow": {
    "id": "wfl_123",
    "name": "14-Day SaaS Demo Nurture",
    "steps": [
      {
        "day": 0,
        "action": "send_sms",
        "content": "Hi {{first_name}}! Thanks for your interest in our platform. When would be a good time for a quick demo?",
        "wait_for_reply": true
      },
      {
        "day": 1,
        "action": "send_email",
        "subject": "5 Ways Our Platform Can Transform Your Business",
        "content": "Personalized email content here..."
      },
      {
        "day": 3,
        "action": "conditional_branch",
        "condition": "opened_email",
        "true_path": "send_case_study",
        "false_path": "send_sms_followup"
      }
    ]
  }
}
```

#### Trigger Workflow for Contact
```bash
curl -X POST https://api.hodos.marketing/api/v1/ghl/workflows/trigger \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{
    "workflow_id": "wfl_123",
    "contact_id": "cont_456",
    "trigger_data": {
      "source": "landing_page",
      "campaign": "summer_promo"
    }
  }'
```

### Messaging & Communication

#### Send SMS Message
```bash
curl -X POST https://api.hodos.marketing/api/v1/ghl/messages/send \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{
    "contact_id": "cont_456",
    "message": "Hi {{first_name}}, your appointment is confirmed for {{appointment_date}} at {{appointment_time}}.",
    "type": "sms"
  }'
```

#### Get Conversation History
```bash
curl -X GET https://api.hodos.marketing/api/v1/ghl/conversations?contact_id=cont_456 \
  -H "Authorization: Bearer {token}"
```

### Pipeline & Opportunity Management

#### Create Opportunity
```bash
curl -X POST https://api.hodos.marketing/api/v1/ghl/opportunities \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{
    "contact_id": "cont_456",
    "pipeline_id": "pipe_789",
    "stage_id": "stage_001",
    "name": "Jane Doe - Enterprise Plan",
    "value": 5000,
    "source": "inbound_call",
    "assigned_to": "user_123"
  }'
```

#### AI Pipeline Optimization
```bash
curl -X POST https://api.hodos.marketing/api/v1/ghl/ai/optimize-pipeline \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{
    "pipeline_id": "pipe_789",
    "optimization_goal": "increase_conversion",
    "time_period": "last_90_days"
  }'
```

### Appointment Scheduling

#### Create Appointment
```bash
curl -X POST https://api.hodos.marketing/api/v1/ghl/appointments \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{
    "contact_id": "cont_456",
    "calendar_id": "cal_123",
    "start_time": "2025-02-01T14:00:00Z",
    "end_time": "2025-02-01T15:00:00Z",
    "title": "Strategy Consultation",
    "description": "Discussion about marketing strategy and goals",
    "reminder_minutes": 60,
    "meeting_url": "https://zoom.us/j/123456789"
  }'
```

## 🤖 AI-Powered Features

### 1. AI Nurture Sequence Generator

```bash
curl -X POST https://api.hodos.marketing/api/v1/ghl/ai/nurture-sequence \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{
    "audience": "real_estate_leads",
    "goal": "schedule_property_viewing",
    "duration_days": 30,
    "touchpoints": 8,
    "channels": ["sms", "email"],
    "personalization_level": "high"
  }'
```

**AI-Generated Nurture Sequence:**
```json
{
  "sequence": {
    "name": "30-Day Real Estate Lead Nurture",
    "touchpoints": [
      {
        "day": 0,
        "channel": "sms",
        "message": "Hi {{first_name}}! I saw you were looking at properties in {{preferred_area}}. I have some exclusive listings that might interest you. When can we chat?",
        "personalization": ["first_name", "preferred_area"]
      },
      {
        "day": 2,
        "channel": "email",
        "subject": "{{first_name}}, check out these 5 hidden gems in {{preferred_area}}",
        "content": "Detailed email with property listings...",
        "cta": "Schedule a viewing"
      },
      {
        "day": 5,
        "channel": "sms",
        "message": "Quick question {{first_name}} - are you looking to move within the next 3 months or just exploring options?",
        "branching_logic": {
          "3_months": "accelerate_sequence",
          "exploring": "educational_content"
        }
      }
    ]
  }
}
```

### 2. AI Customer Journey Mapping

```bash
curl -X POST https://api.hodos.marketing/api/v1/ghl/ai/customer-journey \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{
    "business_type": "fitness_studio",
    "customer_lifecycle": [
      "awareness",
      "consideration", 
      "trial",
      "membership",
      "retention",
      "advocacy"
    ],
    "average_customer_value": 150,
    "churn_rate": 0.15
  }'
```

### 3. AI Appointment Optimization

```bash
curl -X POST https://api.hodos.marketing/api/v1/ghl/ai/appointment-optimization \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{
    "calendar_id": "cal_123",
    "optimization_goals": [
      "reduce_no_shows",
      "increase_booking_rate",
      "optimize_schedule_density"
    ],
    "time_period": "next_30_days"
  }'
```

## 🪝 Webhook Integration

### Setting Up Webhooks

1. **Configure Webhook Endpoint**
   ```bash
   curl -X POST https://api.hodos.marketing/api/v1/ghl/webhook \
     -H "Authorization: Bearer {token}" \
     -H "Content-Type: application/json" \
     -d '{
       "events": [
         "contact.created",
         "contact.updated",
         "opportunity.stage_changed",
         "appointment.booked",
         "sms.received",
         "workflow.completed"
       ]
     }'
   ```

2. **Webhook URL**: `https://api.hodos.marketing/api/v1/ghl/webhook`

### Webhook Event Examples

#### Contact Created
```json
{
  "type": "contact.created",
  "locationId": "loc_ABC123",
  "contactId": "cont_789",
  "contact": {
    "id": "cont_789",
    "firstName": "John",
    "lastName": "Smith",
    "email": "john@example.com",
    "phone": "+1234567890",
    "tags": ["new-lead"],
    "source": "facebook_ad"
  }
}
```

#### SMS Received
```json
{
  "type": "sms.received",
  "locationId": "loc_ABC123",
  "contactId": "cont_789",
  "conversationId": "conv_123",
  "message": {
    "id": "msg_456",
    "body": "Yes, I'm interested in learning more!",
    "direction": "inbound",
    "timestamp": "2025-01-15T10:30:00Z"
  }
}
```

### Webhook Security

Verify webhook signatures:

```python
import hmac
import hashlib

def verify_ghl_webhook(payload: str, signature: str, secret: str) -> bool:
    expected = hmac.new(
        secret.encode('utf-8'),
        payload.encode('utf-8'),
        hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(f"sha256={expected}", signature)
```

## 📋 Best Practices

### 1. Contact Management
- **Sync Frequency**: Run full sync daily, incremental sync hourly
- **Custom Fields**: Map all important fields for personalization
- **Tags**: Use consistent naming convention (e.g., `source_facebook`, `status_active`)
- **Deduplication**: Always check for existing contacts before creating

### 2. Campaign Optimization
- **Segment Wisely**: Use tags and custom fields for precise targeting
- **Test Messages**: Always test with a small group first
- **Timing**: Schedule based on recipient timezone
- **Compliance**: Include opt-out instructions in all messages

### 3. Workflow Design
- **Start Simple**: Begin with basic workflows and add complexity
- **Use Delays**: Space out messages to avoid overwhelming contacts
- **Branch Logic**: Use conditional paths based on engagement
- **Exit Conditions**: Define clear success and failure criteria

### 4. API Usage
- **Rate Limits**: GHL allows 1,000 requests per minute
- **Batch Operations**: Use bulk endpoints when available
- **Error Handling**: Implement exponential backoff for retries
- **Logging**: Track all API calls for debugging

### 5. Data Management
- **Regular Backups**: Export contacts and data regularly
- **Data Hygiene**: Clean invalid phone numbers and emails
- **GDPR Compliance**: Respect opt-outs and data deletion requests
- **Audit Trail**: Log all changes for compliance

## 🔧 Troubleshooting

### Common Issues

#### 1. Authentication Errors
```json
{
  "error": "Invalid API Key",
  "code": "AUTH_001"
}
```
**Solution**: Verify your GHL_API_KEY in the .env file

#### 2. Contact Not Found
```json
{
  "error": "Contact not found",
  "code": "CONTACT_404"
}
```
**Solution**: Sync contacts from GHL or create the contact first

#### 3. Workflow Trigger Failed
```json
{
  "error": "Workflow not active",
  "code": "WORKFLOW_INACTIVE"
}
```
**Solution**: Activate the workflow in GHL dashboard

#### 4. SMS Delivery Failed
```json
{
  "error": "Invalid phone number",
  "code": "SMS_INVALID_PHONE"
}
```
**Solution**: Ensure phone numbers include country code

### Debug Mode

Enable detailed logging:
```python
# In your .env file
GHL_DEBUG=true
LOG_LEVEL=debug
```

### Health Check

```bash
curl -X GET https://api.hodos.marketing/api/v1/ghl/health \
  -H "Authorization: Bearer {token}"
```

**Healthy Response:**
```json
{
  "status": "healthy",
  "ghl_connected": true,
  "location_id": "loc_ABC123",
  "webhooks_active": true,
  "last_sync": "2025-01-15T10:00:00Z",
  "pending_messages": 0,
  "active_workflows": 15
}
```

## 📚 Additional Resources

### Code Examples

#### Complete Campaign Flow
```python
from hodos import HodosClient

# Initialize client
client = HodosClient(api_key="your-api-key")

# 1. Sync contacts from GHL
sync_result = await client.ghl.sync_contacts(
    sync_mode="incremental",
    tag_filter=["lead", "active"]
)

# 2. Create AI-powered nurture campaign
campaign = await client.ghl.create_ai_campaign(
    name="Q1 Lead Nurture",
    goal="convert_to_customer",
    audience_tags=["lead"],
    duration_days=30
)

# 3. Launch campaign
await client.ghl.launch_campaign(
    campaign_id=campaign.id,
    test_mode=False
)

# 4. Monitor performance
metrics = await client.ghl.get_campaign_analytics(
    campaign_id=campaign.id,
    metrics=["sent", "delivered", "replied", "converted"]
)
```

#### Advanced Workflow Automation
```python
# Create complex workflow with AI
workflow = await client.ghl.ai.design_workflow(
    name="Customer Onboarding Flow",
    stages=[
        {
            "name": "Welcome",
            "channels": ["sms", "email"],
            "timing": "immediate"
        },
        {
            "name": "Setup Assistance",
            "channels": ["email"],
            "timing": "day_1",
            "condition": "not_logged_in"
        },
        {
            "name": "Success Check",
            "channels": ["sms"],
            "timing": "day_7",
            "branch_on": "product_usage"
        }
    ],
    personalization_fields=["first_name", "company", "plan_type"]
)

# Deploy workflow
await client.ghl.deploy_workflow(workflow.id)
```

### API Reference
- **Base URL**: `https://api.hodos.marketing/api/v1/ghl`
- **Authentication**: Bearer token (HODOS API key)
- **Rate Limits**: 1,000 requests/minute
- **Webhook URL**: `https://api.hodos.marketing/api/v1/ghl/webhook`

### Support Resources
- **Documentation**: [docs.hodos.marketing/ghl](https://docs.hodos.marketing/ghl)
- **API Status**: [status.hodos.marketing](https://status.hodos.marketing)
- **Support**: ghl-support@hodos.marketing
- **Developer Forum**: [developers.hodos.marketing/ghl](https://developers.hodos.marketing/ghl)

---

**© 2025 HODOS Marketing. GoHighLevel Integration Guide v1.0**