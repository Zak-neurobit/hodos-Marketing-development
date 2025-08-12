# Enhanced Email Marketing Features

## Overview

The HODOS Marketing Platform now includes revolutionary email marketing capabilities with AI-powered content generation, visual template builder, and advanced A/B testing.

## Key Features

### 1. Visual Email Builder

#### Drag-and-Drop Interface
- **15+ Pre-built Blocks**: Headers, heroes, text, images, buttons, columns, social links, videos, testimonials, products, countdown timers, surveys, and dynamic content
- **Responsive Design**: Automatically adapts to mobile, tablet, and desktop
- **Real-time Preview**: See changes instantly across devices
- **AI-Powered Design**: Get design suggestions based on your brand and goals

#### Template Management
- **Pre-built Templates**: Welcome series, newsletters, promotional, abandoned cart, event invitations
- **Import HTML**: Convert any HTML email into an editable template
- **Save to GoHighLevel**: Sync templates directly to GHL CRM
- **Version Control**: Track changes and revert to previous versions

#### API Endpoints
```bash
# Create visual template
POST /api/v1/email/templates/visual-builder
{
  "name": "Summer Sale Template",
  "category": "promotional",
  "use_ai_design": true,
  "blocks": [
    {
      "type": "hero",
      "content": {
        "headline": "Summer Sale - 50% Off!",
        "subheadline": "Limited time offer",
        "cta_button": "Shop Now"
      }
    }
  ]
}

# Update block
PUT /api/v1/email/templates/visual-builder/blocks
{
  "template_id": "template_123",
  "block_id": "block_456",
  "content": {
    "headline": "Updated Headline"
  }
}

# Preview template
POST /api/v1/email/templates/{template_id}/preview
{
  "device": "mobile",
  "preview_data": {
    "first_name": "John",
    "company": "Acme Corp"
  }
}
```

### 2. Advanced A/B Testing

#### Test Types
1. **Subject Line Testing**
   - AI generates variants with different emotional appeals
   - Tests urgency, personalization, questions, numbers
   - Predicts open rates before sending

2. **Content Testing**
   - Different storytelling approaches
   - Data-driven vs emotional content
   - Educational vs promotional

3. **CTA Testing**
   - Button text variations
   - Color and style optimization
   - Placement testing

4. **Send Time Testing**
   - Optimal time discovery
   - Timezone-aware delivery
   - Day of week optimization

5. **From Name Testing**
   - Company vs personal name
   - Department variations
   - CEO/founder testing

6. **Design Testing**
   - Layout variations
   - Image-to-text ratios
   - Color scheme testing

7. **Personalization Testing**
   - No personalization vs basic vs advanced
   - Dynamic content effectiveness
   - Behavioral targeting

#### Statistical Analysis
- **Real-time Significance Testing**: Know when results are statistically significant
- **Confidence Intervals**: Understand the range of expected performance
- **Power Analysis**: Calculate required sample sizes
- **Multi-armed Bandit**: Dynamic traffic allocation to winning variants

#### ML-Powered Optimization
- **Predictive Outcomes**: Forecast test results before completion
- **Historical Learning**: Learn from past tests to improve future campaigns
- **Automatic Winner Selection**: Let AI choose the best variant
- **Feature Importance**: Understand what drives performance

#### API Endpoints
```bash
# Create A/B test with AI-generated variants
POST /api/v1/email/ab-tests
{
  "campaign_id": "campaign_123",
  "test_type": "subject_line",
  "auto_generate_variants": true,
  "num_variants": 3,
  "test_config": {
    "split_type": "dynamic",
    "algorithm": "thompson_sampling",
    "auto_select_winner": true
  }
}

# Get test results with predictions
GET /api/v1/email/ab-tests/{test_id}/results?include_predictions=true

# Get optimization insights
GET /api/v1/email/ab-tests/optimization-insights
```

### 3. Integration with CrewAI Agents

The email marketing system integrates with CrewAI agents for:

1. **Content Generation**
   - Email copywriting agent
   - Subject line optimization agent
   - Personalization agent

2. **Design Assistance**
   - Layout optimization agent
   - Color scheme selection agent
   - Image selection agent

3. **Performance Analysis**
   - Campaign analysis agent
   - A/B test interpretation agent
   - Recommendation agent

## Usage Examples

### Creating a Complete Email Campaign with Visual Builder and A/B Testing

```python
import requests

# Step 1: Create visual template with AI design
template_response = requests.post(
    "https://api.hodosmarketing.com/api/v1/email/templates/visual-builder",
    json={
        "workspace_id": "workspace_123",
        "name": "Black Friday Campaign",
        "category": "promotional",
        "use_ai_design": True,
        "blocks": [
            {"type": "header"},
            {"type": "hero", "content": {"headline": "Black Friday Mega Sale"}},
            {"type": "countdown", "content": {"end_date": "2024-11-29"}},
            {"type": "columns", "content": {"columns": 3}},
            {"type": "footer"}
        ]
    },
    headers={"Authorization": "Bearer YOUR_TOKEN"}
)

template_id = template_response.json()["template_id"]

# Step 2: Create campaign with the template
campaign_response = requests.post(
    "https://api.hodosmarketing.com/api/v1/email/campaigns",
    json={
        "workspace_id": "workspace_123",
        "name": "Black Friday Campaign",
        "template_id": template_id,
        "list_id": "list_123",
        "subject_line": "Black Friday Sale - Up to 70% Off!",
        "ai_personalization": True
    },
    headers={"Authorization": "Bearer YOUR_TOKEN"}
)

campaign_id = campaign_response.json()["campaign_id"]

# Step 3: Create A/B test for subject lines
ab_test_response = requests.post(
    "https://api.hodosmarketing.com/api/v1/email/ab-tests",
    json={
        "workspace_id": "workspace_123",
        "campaign_id": campaign_id,
        "test_type": "subject_line",
        "auto_generate_variants": True,
        "num_variants": 4,
        "test_config": {
            "split_type": "dynamic",
            "algorithm": "thompson_sampling",
            "test_duration_hours": 6,
            "auto_select_winner": True
        }
    },
    headers={"Authorization": "Bearer YOUR_TOKEN"}
)

test_id = ab_test_response.json()["test_id"]

# Step 4: Start the test
start_response = requests.post(
    f"https://api.hodosmarketing.com/api/v1/email/ab-tests/{test_id}/start",
    json={"list_id": "list_123"},
    headers={"Authorization": "Bearer YOUR_TOKEN"}
)

# Step 5: Monitor results
import time

while True:
    results = requests.get(
        f"https://api.hodosmarketing.com/api/v1/email/ab-tests/{test_id}/results",
        headers={"Authorization": "Bearer YOUR_TOKEN"}
    ).json()
    
    print(f"Test Status: {results['status']}")
    
    if results['status'] == 'completed':
        print(f"Winner: {results['winner']['name']}")
        print(f"Improvement: {results['business_impact']['lift']['open_rate']:.2%}")
        break
    
    time.sleep(3600)  # Check every hour
```

### Using the Visual Builder Programmatically

```javascript
// Add interactive elements to template
const response = await fetch('/api/v1/email/templates/visual-builder/blocks', {
    method: 'POST',
    headers: {
        'Authorization': 'Bearer YOUR_TOKEN',
        'Content-Type': 'application/json'
    },
    body: JSON.stringify({
        template_id: 'template_123',
        block_type: 'survey',
        position: 3,
        content: {
            question: 'How satisfied are you with our service?',
            type: 'nps',
            options: Array.from({length: 11}, (_, i) => i)
        }
    })
});

// Preview on different devices
const devices = ['mobile', 'tablet', 'desktop'];

for (const device of devices) {
    const preview = await fetch(`/api/v1/email/templates/${templateId}/preview`, {
        method: 'POST',
        headers: {
            'Authorization': 'Bearer YOUR_TOKEN',
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({
            device: device,
            preview_data: {
                first_name: 'Sarah',
                last_purchase: 'Premium Plan',
                loyalty_points: 2500
            }
        })
    });
    
    console.log(`${device} preview:`, await preview.json());
}
```

### Advanced A/B Testing with Multi-Armed Bandit

```python
# Create dynamic allocation test
test_config = {
    "campaign_id": campaign_id,
    "test_type": "content",
    "variants": [
        {
            "name": "Story-driven",
            "body": story_content,
            "strategy": "storytelling"
        },
        {
            "name": "Data-focused", 
            "body": data_content,
            "strategy": "data-driven"
        },
        {
            "name": "Social Proof",
            "body": testimonial_content,
            "strategy": "social_proof"
        }
    ],
    "test_config": {
        "split_type": "dynamic",
        "algorithm": "thompson_sampling",
        "min_sample_size": 500,
        "confidence_level": 0.99,
        "auto_select_winner": True
    }
}

# The system will automatically:
# 1. Start with even split to gather initial data
# 2. Progressively allocate more traffic to better performers
# 3. Maintain exploration to avoid local optima
# 4. Declare winner when statistical significance reached
```

## Best Practices

### Visual Builder
1. **Mobile-First Design**: Always preview and test on mobile devices
2. **Accessibility**: Use alt text for images and proper heading hierarchy
3. **Loading Speed**: Optimize images and limit total email size
4. **Dark Mode**: Test how your emails look in dark mode

### A/B Testing
1. **One Variable at a Time**: Test single elements for clear insights
2. **Sufficient Sample Size**: Use power analysis to determine sample needs
3. **Test Duration**: Allow tests to run through different days/times
4. **Learn and Iterate**: Use insights from past tests to inform future ones

### Performance Optimization
1. **Deliverability**: Monitor sender reputation and authentication
2. **Engagement Tracking**: Use pixel tracking and link click analytics
3. **List Hygiene**: Regularly clean inactive subscribers
4. **Personalization**: Use dynamic content based on user behavior

## Technical Specifications

### Email Rendering
- Support for all major email clients (Gmail, Outlook, Apple Mail, etc.)
- Responsive design with media queries
- Fallbacks for unsupported CSS
- VML for Outlook compatibility

### Performance
- Template rendering: <100ms
- A/B test allocation: <50ms
- Real-time metric updates
- Concurrent test support

### Scalability
- Handles millions of emails per hour
- Distributed A/B test processing
- Horizontal scaling for visual builder
- CDN integration for assets

## Compliance

### GDPR/CCPA
- One-click unsubscribe
- Data portability
- Right to deletion
- Consent management

### CAN-SPAM
- Physical address inclusion
- Clear sender identification
- Unsubscribe honor within 10 days
- No misleading subject lines

### Email Authentication
- SPF configuration
- DKIM signing
- DMARC policies
- BIMI support