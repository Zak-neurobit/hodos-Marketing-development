# GoHighLevel Integration Guide

This guide covers the complete GoHighLevel (GHL) CRM integration in the HODOS Marketing Platform.

## Overview

The HODOS Marketing Platform now includes a comprehensive integration with GoHighLevel CRM, providing:

- **Complete CRM synchronization** with bi-directional contact management
- **Automated workflow orchestration** with AI-powered design
- **Multi-channel campaign management** (SMS, Email, Voice)
- **Pipeline and opportunity tracking** with intelligent automation
- **Appointment scheduling** with show rate optimization
- **Advanced analytics** with real-time webhook integration

## Features

### 🎯 CRM Management
- **Contact Sync**: Bi-directional contact synchronization with GHL
- **Custom Fields**: Full custom field mapping and updates
- **Tags & Segmentation**: Advanced contact segmentation and tagging
- **Activity Timeline**: Complete activity tracking and history

### 🤖 Workflow Automation
- **AI Workflow Design**: CrewAI agent creates optimized workflows
- **Trigger Management**: Sophisticated trigger conditions and actions
- **Multi-Channel Sequences**: SMS, email, and voice orchestration
- **Behavioral Targeting**: Dynamic content based on user behavior

### 💼 Sales Pipeline
- **Opportunity Management**: Create and track sales opportunities
- **Stage Automation**: Automated stage progression and notifications
- **Pipeline Analytics**: Advanced conversion and velocity tracking
- **Deal Acceleration**: AI-powered deal closing recommendations

### 📅 Appointment System
- **Calendar Integration**: Seamless calendar sync and management
- **Automated Scheduling**: Smart appointment booking workflows
- **Reminder Sequences**: Customizable reminder campaigns
- **Show Rate Optimization**: AI-driven appointment optimization

### 📊 AI-Powered Features
- **CRM Automation Agent**: Designs workflows and optimizes processes
- **Pipeline Optimizer**: Analyzes and improves conversion rates  
- **Customer Journey Mapping**: Creates personalized user experiences
- **Nurture Sequence Generator**: AI-crafted lead nurturing campaigns

## Setup Instructions

### 1. GoHighLevel Configuration

1. **Get API Credentials**:
   - Log into your GoHighLevel account
   - Go to Settings > Integrations > API
   - Generate an API key with full permissions
   - Note your Location ID

2. **Configure Webhooks**:
   - In GHL, go to Settings > Integrations > Webhooks
   - Add webhook URL: `https://your-domain.com/api/v1/ghl/webhook`
   - Enable events: Contact Created, Contact Updated, Message Sent, Conversation Updated

### 2. HODOS Platform Configuration

Add these environment variables to your `.env` file:

```env
# GoHighLevel CRM Integration
GHL_API_KEY=your_ghl_api_key_here
GHL_LOCATION_ID=your_ghl_location_id_here
GHL_WEBHOOK_SECRET=your_webhook_secret_here
```

### 3. Database Migration

Run the database migration to create GHL tables:

```bash
cd backend
alembic upgrade head
```

### 4. Test Connection

Use the API endpoint to test your connection:

```bash
POST /api/v1/ghl/config/test
```

## API Endpoints

### Contact Management
```
POST /api/v1/ghl/contacts/sync          # Sync contacts with GHL
GET  /api/v1/ghl/contacts               # List GHL contacts
GET  /api/v1/ghl/contacts/{id}          # Get contact details
GET  /api/v1/ghl/contacts/{id}/activities # Get contact activities
```

### Campaign Management
```
POST /api/v1/ghl/campaigns              # Create GHL campaign
GET  /api/v1/ghl/campaigns              # List campaigns
GET  /api/v1/ghl/campaigns/{id}         # Get campaign details
POST /api/v1/ghl/campaigns/{id}/send    # Send campaign
GET  /api/v1/ghl/campaigns/{id}/analytics # Campaign analytics
```

### Messaging
```
POST /api/v1/ghl/messages/send          # Send single message
GET  /api/v1/ghl/messages               # List messages
GET  /api/v1/ghl/conversations          # Get conversations
```

### Workflow Automation
```
POST /api/v1/ghl/workflows              # Create workflow
GET  /api/v1/ghl/workflows              # List workflows
POST /api/v1/ghl/workflows/{id}/trigger # Trigger workflow
```

### AI-Powered Features
```
POST /api/v1/ghl/ai/nurture-sequence    # Generate nurture sequence
POST /api/v1/ghl/ai/optimize-pipeline   # Optimize sales pipeline
POST /api/v1/ghl/ai/customer-journey    # Design customer journey
POST /api/v1/ghl/ai/appointment-optimization # Optimize appointments
```

## Usage Examples

### 1. Sync Contact with GHL

```python
import httpx

# Sync a contact
contact_data = {
    "first_name": "John",
    "last_name": "Doe",
    "email": "john@example.com",
    "phone": "+1234567890",
    "tags": ["lead", "marketing"],
    "custom_fields": {
        "company": "ACME Corp",
        "lead_source": "Website"
    }
}

response = await client.post(
    "/api/v1/ghl/contacts/sync",
    json=contact_data
)
```

### 2. Create SMS Campaign

```python
# Create and send SMS campaign
campaign_data = {
    "name": "Welcome Campaign",
    "message": "Welcome {{first_name}}! Thanks for joining us.",
    "tags": ["new_lead"],
    "schedule_time": "2025-01-15T10:00:00Z"
}

response = await client.post(
    "/api/v1/ghl/campaigns",
    json=campaign_data
)
```

### 3. Generate AI Nurture Sequence

```python
# Use AI to create nurture sequence
sequence_request = {
    "lead_source": "Facebook Ad",
    "product_info": {
        "name": "Marketing Consultation",
        "price": 500,
        "description": "1-hour marketing strategy session"
    },
    "sequence_length": 7,
    "channels": ["sms", "email"]
}

response = await client.post(
    "/api/v1/ghl/ai/nurture-sequence",
    json=sequence_request
)
```

### 4. Optimize Sales Pipeline

```python
# AI pipeline optimization
pipeline_data = {
    "stages": ["Lead", "Qualified", "Proposal", "Closed"],
    "avg_deal_size": 2500,
    "conversion_rate": 15,
    "avg_cycle_days": 45
}

conversion_goals = {
    "target_rate": 25,
    "target_days": 30
}

response = await client.post(
    "/api/v1/ghl/ai/optimize-pipeline",
    json={
        "pipeline_data": pipeline_data,
        "conversion_goals": conversion_goals
    }
)
```

## Webhook Events

The integration handles these GHL webhook events:

- **ContactCreate**: New contact created
- **ContactUpdate**: Contact information updated
- **InboundMessage**: Incoming SMS/email received
- **OutboundMessage**: Message sent status update
- **ConversationUnreadUpdate**: Unread message count changed
- **OpportunityCreate**: New opportunity created
- **OpportunityStageChange**: Opportunity moved between stages

## Best Practices

### 1. Contact Management
- Always sync contacts bidirectionally
- Use custom fields for HODOS-specific data
- Implement proper tag strategies for segmentation
- Monitor contact engagement metrics

### 2. Campaign Optimization
- Use AI agents for workflow design
- Test campaigns with small segments first
- Monitor delivery rates and engagement
- Implement proper opt-out handling

### 3. Pipeline Management
- Set up automated stage progression
- Use AI recommendations for optimization
- Track velocity and conversion metrics
- Implement proper lead scoring

### 4. Automation Strategy
- Start with simple workflows
- Use behavioral triggers effectively
- Monitor automation performance
- Continuously optimize based on data

## Troubleshooting

### Common Issues

1. **API Connection Failed**
   - Verify API key and location ID
   - Check network connectivity
   - Ensure proper permissions

2. **Contact Sync Issues**
   - Check custom field mappings
   - Verify phone number formats
   - Review tag assignments

3. **Webhook Not Receiving**
   - Verify webhook URL configuration
   - Check SSL certificate
   - Review webhook secret

4. **Workflow Not Triggering**
   - Check trigger conditions
   - Verify contact eligibility
   - Review workflow status

### Debug Endpoints

```
GET /api/v1/ghl/config/location        # Check location config
POST /api/v1/ghl/config/test           # Test API connection
```

## Support

For GHL integration support:
- Email: ghl-support@hodos.marketing  
- Documentation: https://docs.hodos.marketing/ghl
- Community: https://community.hodos.marketing

---

**© 2025 HODOS Marketing. All Rights Reserved.**