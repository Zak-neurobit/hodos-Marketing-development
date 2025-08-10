#!/usr/bin/env python3
"""
Demo of Integrations Hub
Third-party service connections (Zapier, Slack, CRM)
"""

import asyncio
import json
from datetime import datetime

print("\n🔌 HODOS INTEGRATIONS HUB")
print("=" * 70)
print("Connect Your Marketing Stack\n")

# Demo workspace
WORKSPACE_ID = "ws_123456"

print("📋 AVAILABLE INTEGRATIONS")
print("=" * 50)

integrations = [
    {
        "name": "Zapier",
        "icon": "⚡",
        "status": "Not Connected",
        "description": "Automate workflows with 5000+ apps",
        "features": [
            "Trigger on new campaigns",
            "Send performance alerts",
            "Create tasks in project tools",
            "Update spreadsheets automatically"
        ]
    },
    {
        "name": "Slack",
        "icon": "💬",
        "status": "Connected",
        "description": "Real-time team notifications",
        "features": [
            "Campaign launch alerts",
            "Performance thresholds",
            "Budget warnings",
            "AI content approvals"
        ]
    },
    {
        "name": "Salesforce",
        "icon": "☁️",
        "status": "Not Connected",
        "description": "Sync with your CRM",
        "features": [
            "Lead attribution",
            "Campaign ROI tracking",
            "Contact synchronization",
            "Opportunity influence"
        ]
    },
    {
        "name": "HubSpot",
        "icon": "🟠",
        "status": "Not Connected",
        "description": "Marketing automation sync",
        "features": [
            "Contact list sync",
            "Campaign performance",
            "Email engagement",
            "Lead scoring updates"
        ]
    },
    {
        "name": "Webhooks",
        "icon": "🔗",
        "status": "2 Active",
        "description": "Custom API integrations",
        "features": [
            "Real-time event streaming",
            "HMAC authentication",
            "Retry with backoff",
            "Event filtering"
        ]
    }
]

for integration in integrations:
    print(f"\n{integration['icon']} {integration['name']}")
    print(f"   Status: {integration['status']}")
    print(f"   {integration['description']}")
    print("   Features:")
    for feature in integration['features']:
        print(f"   • {feature}")

print("\n\n⚡ ZAPIER INTEGRATION")
print("=" * 50)

print("\n1️⃣ Setting up Zapier App...")
print("   Generated App Key: zap_ws_12345_1706620800")
print("   Webhook URL: https://api.hodos.ai/webhooks/zapier/zap_ws_12345_1706620800")
print("   Auth URL: https://api.hodos.ai/integrations/zapier/auth")

print("\n2️⃣ Available Triggers:")
triggers = [
    ("new_campaign", "New Campaign Created", "When a campaign is launched"),
    ("campaign_performance", "Performance Threshold", "When metrics reach target"),
    ("ai_content_generated", "AI Content Ready", "When AI generates content"),
    ("budget_alert", "Budget Warning", "When spending approaches limit")
]

for key, name, desc in triggers:
    print(f"   • {name}")
    print(f"     Trigger: {key}")
    print(f"     {desc}")

print("\n3️⃣ Available Actions:")
actions = [
    ("create_campaign", "Create Campaign", "Launch a new campaign"),
    ("pause_campaign", "Pause Campaign", "Pause active campaign"),
    ("generate_content", "Generate AI Content", "Create content with AI"),
    ("update_budget", "Update Budget", "Modify campaign budget")
]

for key, name, desc in actions:
    print(f"   • {name}")
    print(f"     Action: {key}")
    print(f"     {desc}")

print("\n4️⃣ Example Zap Workflows:")
print("   → New Campaign → Send Slack Message → Create Asana Task")
print("   → Performance Alert → Update Google Sheet → Send Email")
print("   → AI Content Generated → Post to Approval Channel → Create Review")

print("\n\n💬 SLACK INTEGRATION")
print("=" * 50)

print("\n1️⃣ OAuth Connection")
print("   Workspace: HODOS Marketing Team")
print("   Bot User: @hodos-bot")
print("   Permissions: chat:write, channels:read, commands")

print("\n2️⃣ Connected Channels:")
channels = [
    ("#general", "All team updates"),
    ("#campaigns", "Campaign notifications"),
    ("#alerts", "Performance alerts"),
    ("#ai-content", "AI generated content")
]

for channel, purpose in channels:
    print(f"   {channel:<15} - {purpose}")

print("\n3️⃣ Notification Examples:")

# Simulate notifications
notifications = [
    {
        "channel": "#campaigns",
        "type": "success",
        "title": "🚀 Campaign Launched",
        "message": "Facebook campaign 'Summer Sale 2024' is now live!",
        "fields": [
            ("Budget", "$5,000"),
            ("Duration", "14 days"),
            ("Target", "1M impressions")
        ]
    },
    {
        "channel": "#alerts",
        "type": "warning",
        "title": "⚠️ Performance Alert",
        "message": "Google Ads campaign CTR dropped below threshold",
        "fields": [
            ("Current CTR", "0.8%"),
            ("Threshold", "1.2%"),
            ("Action", "Review targeting")
        ]
    },
    {
        "channel": "#ai-content",
        "type": "info",
        "title": "🤖 AI Content Generated",
        "message": "New ad variations ready for review",
        "fields": [
            ("Campaign", "Product Launch Q1"),
            ("Variations", "5 headlines, 3 images"),
            ("Review Link", "app.hodos.ai/content/123")
        ]
    }
]

for notif in notifications:
    print(f"\n   📨 {notif['channel']}")
    print(f"      {notif['title']}")
    print(f"      {notif['message']}")
    for field, value in notif['fields']:
        print(f"      {field}: {value}")

print("\n\n☁️ CRM INTEGRATION")
print("=" * 50)

print("\n1️⃣ Salesforce Connection")
print("   Instance: hodos.my.salesforce.com")
print("   API Version: v59.0")
print("   Auth Type: OAuth 2.0")
print("   Sync Direction: Bidirectional")

print("\n2️⃣ Field Mappings:")
mappings = [
    ("HODOS Contact", "→", "Salesforce Lead/Contact"),
    ("Campaign", "→", "Campaign"),
    ("Ad Spend", "→", "Campaign.BudgetedCost"),
    ("Conversions", "→", "Campaign.NumberOfConvertedLeads"),
    ("ROI", "→", "Campaign.ROI__c (custom)")
]

print("\n   HODOS Field          Salesforce Field")
print("   " + "-" * 45)
for hodos, arrow, sf in mappings:
    print(f"   {hodos:<20} {arrow} {sf}")

print("\n3️⃣ Sync Statistics:")
print("   Last Sync: 2024-01-20 10:30:00")
print("   Records Synced:")
print("   • Contacts: 1,250")
print("   • Campaigns: 45")
print("   • Opportunities: 89")
print("   • Total API Calls: 1,384")

print("\n4️⃣ Attribution Example:")
print("""
   Lead: john.doe@example.com
   └─ Source: Facebook Ad
   └─ Campaign: Summer Sale 2024
   └─ Ad Set: Interests - Technology
   └─ Creative: Video_A_Mobile
   └─ Cost: $12.50
   └─ Opportunity: $5,000 (Won)
   └─ ROI: 400%
""")

print("\n\n🔗 WEBHOOK INTEGRATIONS")
print("=" * 50)

print("\n1️⃣ Active Webhooks:")
webhooks = [
    {
        "name": "Analytics Pipeline",
        "url": "https://analytics.company.com/hodos/events",
        "events": ["campaign.created", "campaign.updated", "performance.threshold"],
        "last_triggered": "2 minutes ago",
        "total_calls": "1,234"
    },
    {
        "name": "Custom Dashboard",
        "url": "https://dashboard.company.com/api/webhooks",
        "events": ["*"],  # All events
        "last_triggered": "5 minutes ago",
        "total_calls": "5,678"
    }
]

for webhook in webhooks:
    print(f"\n   🔗 {webhook['name']}")
    print(f"      URL: {webhook['url']}")
    print(f"      Events: {', '.join(webhook['events'])}")
    print(f"      Last Triggered: {webhook['last_triggered']}")
    print(f"      Total Calls: {webhook['total_calls']}")

print("\n2️⃣ Webhook Payload Example:")
payload = {
    "event": "campaign.performance.threshold",
    "timestamp": "2024-01-20T15:30:00Z",
    "workspace_id": "ws_123456",
    "data": {
        "campaign": {
            "id": "camp_789",
            "name": "Summer Sale 2024",
            "platform": "facebook"
        },
        "metric": "ctr",
        "current_value": 2.5,
        "threshold": 2.0,
        "direction": "above"
    }
}

print(json.dumps(payload, indent=2))

print("\n3️⃣ Security:")
print("   • HMAC-SHA256 signatures")
print("   • Secret rotation supported")
print("   • IP allowlisting available")
print("   • Retry with exponential backoff")

print("\n\n🔄 INTEGRATION WORKFLOWS")
print("=" * 50)

print("\n📊 Example Multi-Integration Workflow:")
print("""
1. AI generates new ad content
   ↓
2. Zapier triggers workflow
   ↓
3. Slack notification to #ai-content
   ↓
4. Team approves in Slack
   ↓
5. Campaign launches on Facebook
   ↓
6. Performance data to Salesforce
   ↓
7. Webhook updates dashboard
   ↓
8. Budget alert if threshold hit
""")

print("\n🎯 INTEGRATION BENEFITS")
print("=" * 50)

benefits = [
    ("🚀 Automation", "Reduce manual work by 80%"),
    ("👥 Collaboration", "Keep teams in sync across tools"),
    ("📊 Data Flow", "Unified view of marketing performance"),
    ("⚡ Real-time", "Instant alerts and updates"),
    ("🔄 Workflows", "Complex automations made simple"),
    ("📈 Attribution", "Track ROI across channels")
]

for icon_title, benefit in benefits:
    print(f"\n{icon_title}")
    print(f"  {benefit}")

print("\n\n💻 QUICK START COMMANDS")
print("=" * 50)

print("\n# Setup Zapier")
print("curl -X POST http://localhost:8000/api/v1/integrations/zapier/setup \\")
print("  -H 'Authorization: Bearer YOUR_TOKEN' \\")
print("  -d '{\"workspace_id\": \"ws_123456\"}'")

print("\n# Connect Slack")
print("# 1. Visit: http://localhost:8000/api/v1/integrations/slack/oauth")
print("# 2. Authorize HODOS bot")
print("# 3. Complete setup with returned code")

print("\n# Setup Salesforce")
print("curl -X POST http://localhost:8000/api/v1/integrations/crm/setup \\")
print("  -H 'Authorization: Bearer YOUR_TOKEN' \\")
print("  -d '{")
print("    \"workspace_id\": \"ws_123456\",")
print("    \"crm_type\": \"salesforce\",")
print("    \"credentials\": {")
print("      \"instance_url\": \"https://your.my.salesforce.com\",")
print("      \"access_token\": \"YOUR_TOKEN\",")
print("      \"refresh_token\": \"YOUR_REFRESH_TOKEN\"")
print("    }")
print("  }'")

print("\n# Create Webhook")
print("curl -X POST http://localhost:8000/api/v1/integrations/webhooks/create \\")
print("  -H 'Authorization: Bearer YOUR_TOKEN' \\")
print("  -d '{")
print("    \"workspace_id\": \"ws_123456\",")
print("    \"name\": \"My Analytics\",")
print("    \"url\": \"https://my-analytics.com/webhook\",")
print("    \"events\": [\"campaign.*\", \"performance.*\"]")
print("  }'")

print("\n✨ Integrations Hub - Connect Everything, Automate Everything\n")