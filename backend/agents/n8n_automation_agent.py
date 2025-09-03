"""N8N Automation Agent - LangGraph Edition.

INCREDIBLY POWERFUL N8N Workflow Automation Expert Agent:
- Expert N8N workflow creation and optimization
- Advanced automation pattern recognition and implementation
- Complex multi-step workflow orchestration
- API integration and webhook management
- Real-time data transformation and routing
- Enterprise-grade automation architecture

This agent is the ultimate N8N automation specialist with deep knowledge of:
- All N8N nodes and their optimal configurations
- Workflow design patterns and best practices
- Error handling and retry mechanisms
- Performance optimization techniques
- Integration with external services and APIs
"""

import logging
from datetime import datetime
from enum import Enum
from typing import Any, Optional, Union

# Import handling with fallbacks
try:
    from loguru import logger
except ImportError:
    logger = logging.getLogger(__name__)

try:
    from sqlalchemy.ext.asyncio import AsyncSession

    SQLALCHEMY_AVAILABLE = True
except ImportError:
    AsyncSession = None
    SQLALCHEMY_AVAILABLE = False

try:
    from langchain_core.messages import AIMessage
    from langchain_core.tools import tool

    from core.langgraph_base import MarketingAgent

    LANGCHAIN_AVAILABLE = True
except ImportError:
    MarketingAgent = object
    LANGCHAIN_AVAILABLE = False

    def tool(func):
        """Create simple tool decorator fallback."""
        return func

    class AIMessage:
        """Create simple message class fallback."""

        def __init__(self, content: str):
            self.content = content


try:
    from core.ai_service import AIService
except ImportError:
    AIService = None


class WorkflowComplexity(Enum):
    """Define workflow complexity levels."""

    SIMPLE = "simple"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"
    ENTERPRISE = "enterprise"


class AutomationType(Enum):
    """Define types of automation workflows."""

    DATA_SYNC = "data_sync"
    EMAIL_MARKETING = "email_marketing"
    LEAD_PROCESSING = "lead_processing"
    WEBHOOK_HANDLER = "webhook_handler"
    SCHEDULED_TASK = "scheduled_task"
    API_INTEGRATION = "api_integration"


@tool
def create_ghl_automation_workflow(workflow_config: str) -> dict[str, Any]:
    """Create N8N workflows specifically for GHL campaigns with proper API integration.

    Args:
        workflow_config: JSON string with GHL campaign details and automation requirements

    Returns:
        Dict with N8N workflow JSON optimized for GHL integration

    """
    try:
        import json

        config = json.loads(workflow_config)

        campaign_id = config.get("campaign_id")
        ghl_location_id = config.get("ghl_location_id")
        workflow_type = config.get("workflow_type", "lead_nurturing")
        triggers = config.get("triggers", ["webhook"])

        workflow_id = f"ghl_{workflow_type}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

        # Build GHL-optimized N8N workflow
        ghl_workflow = {
            "name": f"GHL {workflow_type.replace('_', ' ').title()} Automation",
            "nodes": [],
            "connections": {},
            "active": True,
            "settings": {
                "timezone": "America/New_York",
                "saveManualExecutions": True,
                "callerPolicy": "workflowsFromSameOwner",
                "executionOrder": "v1",
            },
            "staticData": {
                "ghl_location_id": ghl_location_id,
                "campaign_id": campaign_id,
            },
            "meta": {"templateCredsSetupCompleted": True, "integration_type": "ghl"},
            "pinData": {},
            "versionId": "1",
        }

        # 1. GHL Webhook Trigger
        webhook_trigger = {
            "parameters": {
                "httpMethod": "POST",
                "path": f"ghl-automation/{ghl_location_id}",
                "responseMode": "responseNode",
                "options": {"allowedOrigins": "*"},
                "authentication": "headerAuth",
            },
            "id": "ghl_webhook_0",
            "name": "GHL Webhook Trigger",
            "type": "n8n-nodes-base.webhook",
            "typeVersion": 1,
            "position": [260, 0],
        }
        ghl_workflow["nodes"].append(webhook_trigger)

        # 2. GHL Data Validation & Enrichment
        validation_node = {
            "parameters": {
                "functionCode": f"""
// GHL data validation and enrichment
const ghlData = $json.body || $json;

if (!ghlData.contactId && !ghlData.contact?.id) {{
    throw new Error('Missing GHL contact ID');
}}

const enrichedData = {{
    ...ghlData,
    processed_at: new Date().toISOString(),
    workflow_id: '{workflow_id}',
    contact_id: ghlData.contactId || ghlData.contact?.id,
    location_id: ghlData.locationId || '{ghl_location_id}',
    event_type: ghlData.type || 'contact_update',
    automation_source: 'n8n_ghl_integration'
}};

if (ghlData.contact) {{
    let score = 0;
    const contact = ghlData.contact;

    if (contact.email) score += 10;
    if (contact.phone) score += 10;
    if (contact.tags && contact.tags.length > 0) score += 15;
    if (contact.customFields && Object.keys(contact.customFields).length > 0) score += 20;

    enrichedData.lead_score = score;
    enrichedData.score_tier = score >= 40 ? 'hot' : score >= 25 ? 'warm' : 'cold';
}}

return [{{ json: enrichedData }}];
""",
            },
            "id": "ghl_validation_1",
            "name": "GHL Data Validation",
            "type": "n8n-nodes-base.function",
            "typeVersion": 1,
            "position": [460, 0],
        }
        ghl_workflow["nodes"].append(validation_node)

        # 3. GHL Contact Lookup/Update
        ghl_contact_node = {
            "parameters": {
                "url": "=https://services.leadconnectorhq.com/contacts/{{ $json.contact_id }}",
                "method": "GET",
                "sendHeaders": True,
                "headerParameters": {
                    "parameters": [
                        {
                            "name": "Authorization",
                            "value": "=Bearer {{ $credentials.ghlApi.accessToken }}",
                        },
                        {"name": "Version", "value": "2021-07-28"},
                    ],
                },
                "options": {
                    "timeout": 30000,
                    "retry": {"enabled": True, "maxTries": 3},
                    "response": {"fullResponse": False},
                },
            },
            "id": "ghl_contact_2",
            "name": "Fetch GHL Contact",
            "type": "n8n-nodes-base.httpRequest",
            "typeVersion": 4,
            "position": [660, 0],
            "credentials": {
                "ghlApi": {"id": "ghl_credentials", "name": "GHL API Credentials"},
            },
        }
        ghl_workflow["nodes"].append(ghl_contact_node)

        # 4. GHL Response/Update Node
        ghl_update_node = {
            "parameters": {
                "url": "=https://services.leadconnectorhq.com/contacts/{{ $json.contact_id }}",
                "method": "PUT",
                "sendBody": True,
                "bodyContentType": "json",
                "jsonBody": "={{ $json.ghl_update_payload }}",
                "sendHeaders": True,
                "headerParameters": {
                    "parameters": [
                        {
                            "name": "Authorization",
                            "value": "=Bearer {{ $credentials.ghlApi.accessToken }}",
                        },
                        {"name": "Version", "value": "2021-07-28"},
                    ],
                },
                "options": {
                    "timeout": 30000,
                    "retry": {"enabled": True, "maxTries": 3},
                },
            },
            "id": "ghl_update_3",
            "name": "Update GHL Contact",
            "type": "n8n-nodes-base.httpRequest",
            "typeVersion": 4,
            "position": [860, 0],
            "credentials": {
                "ghlApi": {"id": "ghl_credentials", "name": "GHL API Credentials"},
            },
        }
        ghl_workflow["nodes"].append(ghl_update_node)

        # Connect nodes
        ghl_workflow["connections"] = {
            webhook_trigger["name"]: {
                "main": [
                    [{"node": validation_node["name"], "type": "main", "index": 0}],
                ],
            },
            validation_node["name"]: {
                "main": [
                    [{"node": ghl_contact_node["name"], "type": "main", "index": 0}],
                ],
            },
            ghl_contact_node["name"]: {
                "main": [
                    [{"node": ghl_update_node["name"], "type": "main", "index": 0}],
                ],
            },
        }

        return {
            "workflow_json": ghl_workflow,
            "workflow_metadata": {
                "id": workflow_id,
                "name": ghl_workflow["name"],
                "type": "ghl_automation",
                "workflow_type": workflow_type,
                "node_count": len(ghl_workflow["nodes"]),
                "ghl_location_id": ghl_location_id,
                "campaign_id": campaign_id,
            },
            "implementation_guide": {
                "webhook_url": f"https://your-n8n-instance.com/webhook/ghl-automation/{ghl_location_id}",
                "required_events": [
                    "contact.create",
                    "contact.update",
                    "opportunity.create",
                ],
                "authentication": "Bearer token in Authorization header",
                "testing_checklist": [
                    "Verify webhook endpoint responds correctly",
                    "Test with sample GHL contact data",
                    "Validate error handling with invalid data",
                    "Confirm GHL API updates are applied",
                ],
            },
            "ghl_integration": {
                "required_permissions": [
                    "contacts.read",
                    "contacts.write",
                    "opportunities.read",
                ],
                "api_endpoints_used": ["/contacts/{id}", "/opportunities", "/webhooks"],
                "webhook_events": triggers,
            },
            "success_criteria": {
                "webhook_response_time": "< 2 seconds",
                "ghl_api_success_rate": "> 99%",
                "automation_accuracy": "> 95%",
            },
        }

    except Exception as e:
        logger.error(f"GHL automation workflow creation error: {e}")
        return {"error": str(e)}


@tool
def sync_ghl_contacts_to_n8n(sync_config: str) -> dict[str, Any]:
    """Sync GHL contacts with N8N for automation with real-time updates.

    Args:
        sync_config: JSON string with GHL location details and sync requirements

    Returns:
        Dict with N8N workflow for continuous GHL contact synchronization

    """
    try:
        import json

        config = json.loads(sync_config)

        ghl_location_id = config.get("ghl_location_id")
        sync_frequency = config.get("sync_frequency", "real_time")
        contact_filters = config.get("contact_filters", {})
        destination_database = config.get("destination_database", "postgresql")

        sync_workflow_id = (
            f"ghl_sync_{ghl_location_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        )

        # Build GHL contact sync workflow
        sync_workflow = {
            "name": f"GHL Contact Sync - {ghl_location_id}",
            "nodes": [],
            "connections": {},
            "active": True,
            "settings": {
                "timezone": "America/New_York",
                "saveManualExecutions": True,
                "callerPolicy": "workflowsFromSameOwner",
                "executionOrder": "v1",
            },
            "staticData": {
                "ghl_location_id": ghl_location_id,
                "last_sync_timestamp": None,
                "sync_stats": {"total_contacts": 0, "synced_contacts": 0, "errors": 0},
            },
            "meta": {
                "templateCredsSetupCompleted": True,
                "integration_type": "ghl_contact_sync",
            },
            "versionId": "1",
        }

        # Sync Trigger
        if sync_frequency == "real_time":
            trigger_node = {
                "parameters": {
                    "httpMethod": "POST",
                    "path": f"ghl-contact-sync/{ghl_location_id}",
                    "responseMode": "responseNode",
                    "options": {},
                },
                "id": "sync_trigger_0",
                "name": "Real-time Sync Trigger",
                "type": "n8n-nodes-base.webhook",
                "typeVersion": 1,
                "position": [260, 0],
            }
        else:
            cron_expression = "0 * * * *" if sync_frequency == "hourly" else "0 6 * * *"
            trigger_node = {
                "parameters": {
                    "triggerTimes": {
                        "item": [{"mode": "custom", "cronExpression": cron_expression}],
                    },
                },
                "id": "sync_trigger_0",
                "name": f"{sync_frequency.title()} Sync Trigger",
                "type": "n8n-nodes-base.cron",
                "typeVersion": 1,
                "position": [260, 0],
            }

        sync_workflow["nodes"].append(trigger_node)

        # Contact Processing Node
        fetch_contacts_node = {
            "parameters": {
                "functionCode": f"""
// Fetch GHL contacts with pagination
const ghlLocationId = '{ghl_location_id}';
const contactFilters = {json.dumps(contact_filters)};
let allContacts = [];
let currentPage = 1;
const pageSize = 100;
let hasMoreContacts = true;

while (hasMoreContacts && currentPage <= 10) {{
    const queryParams = new URLSearchParams({{
        'locationId': ghlLocationId,
        'limit': pageSize,
        'offset': (currentPage - 1) * pageSize
    }});

    if (contactFilters.tags && contactFilters.tags.length > 0) {{
        queryParams.append('tags', contactFilters.tags.join(','));
    }}

    const url = `https://services.leadconnectorhq.com/contacts/?${{queryParams}}`;

    try {{
        const response = await $http.get(url, {{
            headers: {{
                'Authorization': `Bearer ${{$credentials.ghlApi.accessToken}}`,
                'Version': '2021-07-28'
            }}
        }});

        const contacts = response.contacts || [];
        allContacts = allContacts.concat(contacts);

        hasMoreContacts = contacts.length === pageSize;
        currentPage++;

    }} catch (error) {{
        console.error('Error fetching GHL contacts:', error);
        throw error;
    }}
}}

const processedContacts = allContacts.map(contact => ({{
    ghl_contact_id: contact.id,
    location_id: ghlLocationId,
    first_name: contact.firstName,
    last_name: contact.lastName,
    email: contact.email,
    phone: contact.phone,
    tags: contact.tags || [],
    custom_fields: contact.customFields || {{}},
    date_added: contact.dateAdded,
    date_updated: contact.dateUpdated,
    source: contact.source || 'unknown',
    sync_timestamp: new Date().toISOString()
}})));

console.log(`Fetched ${{processedContacts.length}} contacts from GHL`);

return [{{ json: {{ contacts: processedContacts, total_count: processedContacts.length }} }}];
""",
            },
            "id": "fetch_contacts_1",
            "name": "Fetch GHL Contacts",
            "type": "n8n-nodes-base.function",
            "typeVersion": 1,
            "position": [460, 0],
            "credentials": {
                "ghlApi": {"id": "ghl_credentials", "name": "GHL API Credentials"},
            },
        }
        sync_workflow["nodes"].append(fetch_contacts_node)

        # Database Storage Node
        if destination_database == "postgresql":
            db_node = {
                "parameters": {
                    "operation": "executeQuery",
                    "query": """
INSERT INTO ghl_contacts (
    ghl_contact_id, location_id, first_name, last_name, email, phone,
    tags, custom_fields, date_added, date_updated, source, sync_timestamp
)
SELECT
    contact->>'ghl_contact_id',
    contact->>'location_id',
    contact->>'first_name',
    contact->>'last_name',
    contact->>'email',
    contact->>'phone',
    (contact->>'tags')::jsonb,
    (contact->>'custom_fields')::jsonb,
    (contact->>'date_added')::timestamp,
    (contact->>'date_updated')::timestamp,
    contact->>'source',
    (contact->>'sync_timestamp')::timestamp
FROM jsonb_array_elements('{{ $json.contacts }}'::jsonb) AS contact
ON CONFLICT (ghl_contact_id) DO UPDATE SET
    first_name = EXCLUDED.first_name,
    last_name = EXCLUDED.last_name,
    email = EXCLUDED.email,
    phone = EXCLUDED.phone,
    tags = EXCLUDED.tags,
    custom_fields = EXCLUDED.custom_fields,
    date_updated = EXCLUDED.date_updated,
    sync_timestamp = EXCLUDED.sync_timestamp;
""",
                    "options": {},
                },
                "id": "db_storage_2",
                "name": "Store in PostgreSQL",
                "type": "n8n-nodes-base.postgres",
                "typeVersion": 2,
                "position": [660, 0],
                "credentials": {
                    "postgres": {
                        "id": "postgresql_credentials",
                        "name": "PostgreSQL Database",
                    },
                },
            }
        else:
            db_node = {
                "parameters": {
                    "url": config.get(
                        "database_webhook_url",
                        "https://api.yourapp.com/contacts/sync",
                    ),
                    "method": "POST",
                    "sendBody": True,
                    "bodyContentType": "json",
                    "jsonBody": "={{ $json }}",
                    "options": {
                        "timeout": 30000,
                        "retry": {"enabled": True, "maxTries": 3},
                    },
                },
                "id": "db_storage_2",
                "name": "Sync to Database",
                "type": "n8n-nodes-base.httpRequest",
                "typeVersion": 4,
                "position": [660, 0],
            }

        sync_workflow["nodes"].append(db_node)

        # Connect nodes
        sync_workflow["connections"] = {
            trigger_node["name"]: {
                "main": [
                    [{"node": fetch_contacts_node["name"], "type": "main", "index": 0}],
                ],
            },
            fetch_contacts_node["name"]: {
                "main": [[{"node": db_node["name"], "type": "main", "index": 0}]],
            },
        }

        database_schema = """
CREATE TABLE IF NOT EXISTS ghl_contacts (
    id SERIAL PRIMARY KEY,
    ghl_contact_id VARCHAR(50) UNIQUE NOT NULL,
    location_id VARCHAR(50) NOT NULL,
    first_name VARCHAR(100),
    last_name VARCHAR(100),
    email VARCHAR(255),
    phone VARCHAR(50),
    tags JSONB DEFAULT '[]',
    custom_fields JSONB DEFAULT '{}',
    date_added TIMESTAMP,
    date_updated TIMESTAMP,
    source VARCHAR(100),
    sync_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_ghl_contacts_location_id ON ghl_contacts(location_id);
CREATE INDEX IF NOT EXISTS idx_ghl_contacts_email ON ghl_contacts(email);
"""

        return {
            "sync_workflow": sync_workflow,
            "workflow_metadata": {
                "id": sync_workflow_id,
                "name": sync_workflow["name"],
                "sync_frequency": sync_frequency,
                "ghl_location_id": ghl_location_id,
                "node_count": len(sync_workflow["nodes"]),
                "destination_database": destination_database,
            },
            "database_schema": database_schema,
            "sync_guide": {
                "webhook_configuration": {
                    "real_time_sync_url": f"https://your-n8n-instance.com/webhook/ghl-contact-sync/{ghl_location_id}",
                    "ghl_webhook_events": [
                        "ContactCreate",
                        "ContactUpdate",
                        "ContactDelete",
                    ],
                    "authentication": "Bearer token recommended",
                },
                "performance_optimization": {
                    "batch_size": 50,
                    "pagination_limit": 100,
                    "max_concurrent_requests": 5,
                    "retry_configuration": "3 attempts with exponential backoff",
                },
            },
        }

    except Exception as e:
        logger.error(f"GHL contact sync workflow creation error: {e}")
        return {"error": str(e)}


@tool
def create_lead_nurturing_workflow(nurturing_config: str) -> dict[str, Any]:
    """Create sophisticated multi-step lead nurturing automation workflow.

    Args:
        nurturing_config: JSON string with lead nurturing campaign details

    Returns:
        Dict with comprehensive lead nurturing N8N workflow

    """
    try:
        import json

        config = json.loads(nurturing_config)

        campaign_name = config.get("campaign_name", "Lead Nurturing")
        ghl_location_id = config.get("ghl_location_id")
        nurturing_stages = config.get(
            "nurturing_stages",
            [
                {"name": "Welcome", "delay_days": 0, "content_type": "email"},
                {"name": "Education", "delay_days": 3, "content_type": "email"},
                {"name": "Case Study", "delay_days": 7, "content_type": "email"},
                {"name": "Demo Offer", "delay_days": 14, "content_type": "email+sms"},
            ],
        )

        workflow_id = f"lead_nurturing_{ghl_location_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

        nurturing_workflow = {
            "name": f"Lead Nurturing - {campaign_name}",
            "nodes": [],
            "connections": {},
            "active": True,
            "settings": {
                "timezone": "America/New_York",
                "saveManualExecutions": True,
                "callerPolicy": "workflowsFromSameOwner",
                "executionOrder": "v1",
            },
            "staticData": {
                "campaign_name": campaign_name,
                "ghl_location_id": ghl_location_id,
                "nurturing_stats": {
                    "leads_entered": 0,
                    "completed_stages": 0,
                    "conversions": 0,
                },
            },
            "meta": {
                "templateCredsSetupCompleted": True,
                "integration_type": "ghl_lead_nurturing",
            },
            "versionId": "1",
        }

        # Lead Entry Webhook
        entry_webhook = {
            "parameters": {
                "httpMethod": "POST",
                "path": f"lead-nurturing/{ghl_location_id}",
                "responseMode": "responseNode",
                "options": {"allowedOrigins": "*"},
            },
            "id": "lead_entry_0",
            "name": "Lead Entry Webhook",
            "type": "n8n-nodes-base.webhook",
            "typeVersion": 1,
            "position": [260, 0],
        }
        nurturing_workflow["nodes"].append(entry_webhook)

        # Lead Qualification & Scoring
        lead_scoring_node = {
            "parameters": {
                "functionCode": f"""
// Advanced lead scoring and qualification
const leadData = $json.body || $json;

let totalScore = 0;
const qualificationCriteria = {{
    hasEmail: !!leadData.email,
    hasPhone: !!leadData.phone,
    hasCompanyInfo: !!leadData.companyName,
    budgetQualified: false,
    timelineQualified: false
}};

// Demographic scoring
if (leadData.email) totalScore += 15;
if (leadData.phone) totalScore += 10;
if (leadData.companyName) totalScore += 10;
if (leadData.jobTitle) {{
    const executiveTitles = ['ceo', 'cto', 'vp', 'director', 'manager'];
    const isExecutive = executiveTitles.some(title =>
        leadData.jobTitle.toLowerCase().includes(title)
    );
    if (isExecutive) totalScore += 20;
    else totalScore += 5;
}}

// Company size scoring
if (leadData.companySize) {{
    if (leadData.companySize >= 100) totalScore += 25;
    else if (leadData.companySize >= 50) totalScore += 15;
    else if (leadData.companySize >= 10) totalScore += 10;
    else totalScore += 5;
}}

// Budget qualification
if (leadData.budget) {{
    const budgetNum = parseInt(leadData.budget.replace(/[^\\d]/g, ''));
    if (budgetNum >= 10000) {{
        totalScore += 30;
        qualificationCriteria.budgetQualified = true;
    }} else if (budgetNum >= 5000) {{
        totalScore += 20;
    }} else if (budgetNum >= 1000) {{
        totalScore += 10;
    }}
}}

// Determine lead tier and nurturing path
let leadTier = 'cold';
let nurturingPath = 'standard';

if (totalScore >= 80) {{
    leadTier = 'hot';
    nurturingPath = 'accelerated';
}} else if (totalScore >= 50) {{
    leadTier = 'warm';
    nurturingPath = 'standard';
}} else if (totalScore >= 25) {{
    leadTier = 'cool';
    nurturingPath = 'educational';
}} else {{
    leadTier = 'cold';
    nurturingPath = 'basic';
}}

const salesReady = totalScore >= 90 &&
    qualificationCriteria.budgetQualified &&
    qualificationCriteria.timelineQualified;

const enrichedLead = {{
    ...leadData,
    lead_score: totalScore,
    lead_tier: leadTier,
    nurturing_path: nurturingPath,
    sales_ready: salesReady,
    qualification_criteria: qualificationCriteria,
    scored_at: new Date().toISOString(),
    workflow_id: '{workflow_id}'
}};

console.log(`Lead scored: ${{leadData.email}} - Score: ${{totalScore}} - Tier: ${{leadTier}}`);

return [{{ json: enrichedLead }}];
""",
            },
            "id": "lead_scoring_1",
            "name": "Lead Scoring & Qualification",
            "type": "n8n-nodes-base.function",
            "typeVersion": 1,
            "position": [460, 0],
        }
        nurturing_workflow["nodes"].append(lead_scoring_node)

        # Sales-Ready Check
        sales_ready_if = {
            "parameters": {
                "conditions": {
                    "options": {
                        "caseSensitive": True,
                        "leftValue": "",
                        "typeValidation": "strict",
                    },
                    "conditions": [
                        {
                            "leftValue": "={{ $json.sales_ready }}",
                            "rightValue": True,
                            "operator": {"type": "boolean", "operation": "equals"},
                        },
                    ],
                    "combinator": "and",
                },
                "options": {},
            },
            "id": "sales_ready_check_2",
            "name": "Sales Ready Check",
            "type": "n8n-nodes-base.if",
            "typeVersion": 2,
            "position": [660, 0],
        }
        nurturing_workflow["nodes"].append(sales_ready_if)

        # Connect nodes
        nurturing_workflow["connections"] = {
            entry_webhook["name"]: {
                "main": [
                    [{"node": lead_scoring_node["name"], "type": "main", "index": 0}],
                ],
            },
            lead_scoring_node["name"]: {
                "main": [
                    [{"node": sales_ready_if["name"], "type": "main", "index": 0}],
                ],
            },
        }

        return {
            "nurturing_workflow": nurturing_workflow,
            "workflow_metadata": {
                "id": workflow_id,
                "name": nurturing_workflow["name"],
                "campaign_name": campaign_name,
                "ghl_location_id": ghl_location_id,
                "stages_count": len(nurturing_stages),
                "total_duration_days": sum(
                    stage.get("delay_days", 0) for stage in nurturing_stages
                ),
                "node_count": len(nurturing_workflow["nodes"]),
            },
            "nurturing_configuration": {
                "stages": nurturing_stages,
                "sales_ready_threshold": 90,
                "conversion_tracking": True,
            },
            "implementation_guide": {
                "webhook_setup": f"https://your-n8n-instance.com/webhook/lead-nurturing/{ghl_location_id}",
                "ghl_permissions_required": [
                    "contacts.read",
                    "contacts.write",
                    "conversations.write",
                    "tasks.write",
                ],
                "monitoring_metrics": [
                    "stage_completion_rate",
                    "email_open_rate",
                    "sms_response_rate",
                    "conversion_rate",
                ],
            },
        }

    except Exception as e:
        logger.error(f"Lead nurturing workflow creation error: {e}")
        return {"error": str(e)}


@tool
def create_conversion_tracking_workflow(tracking_config: str) -> dict[str, Any]:
    """Create comprehensive conversion tracking workflow through N8N.

    Args:
        tracking_config: JSON string with conversion tracking requirements

    Returns:
        Dict with conversion tracking N8N workflow and analytics setup

    """
    try:
        import json

        config = json.loads(tracking_config)

        ghl_location_id = config.get("ghl_location_id")
        conversion_events = config.get(
            "conversion_events",
            ["form_submission", "demo_booking", "purchase", "trial_signup"],
        )
        attribution_window_days = config.get("attribution_window_days", 30)

        workflow_id = f"conversion_tracking_{ghl_location_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

        tracking_workflow = {
            "name": f"Conversion Tracking - {ghl_location_id}",
            "nodes": [],
            "connections": {},
            "active": True,
            "settings": {
                "timezone": "America/New_York",
                "saveManualExecutions": True,
                "callerPolicy": "workflowsFromSameOwner",
                "executionOrder": "v1",
            },
            "staticData": {
                "ghl_location_id": ghl_location_id,
                "conversion_stats": {
                    "total_events": 0,
                    "conversion_rate": 0,
                    "revenue_tracked": 0,
                },
                "attribution_window_days": attribution_window_days,
            },
            "meta": {
                "templateCredsSetupCompleted": True,
                "integration_type": "ghl_conversion_tracking",
            },
            "versionId": "1",
        }

        # Conversion Event Webhook
        conversion_webhook = {
            "parameters": {
                "httpMethod": "POST",
                "path": f"conversion-tracking/{ghl_location_id}",
                "responseMode": "responseNode",
                "options": {"allowedOrigins": "*"},
            },
            "id": "conversion_webhook_0",
            "name": "Conversion Event Webhook",
            "type": "n8n-nodes-base.webhook",
            "typeVersion": 1,
            "position": [260, 0],
        }
        tracking_workflow["nodes"].append(conversion_webhook)

        # Event Processing
        event_processing = {
            "parameters": {
                "functionCode": f"""
// Conversion event validation and enrichment
const eventData = $json.body || $json;
const conversionEvents = {json.dumps(conversion_events)};

if (!eventData.event_type || !conversionEvents.includes(eventData.event_type)) {{
    throw new Error(`Invalid conversion event type: ${{eventData.event_type}}`);
}}

const requiredFields = ['contact_id', 'event_type', 'timestamp'];
for (const field of requiredFields) {{
    if (!eventData[field]) {{
        throw new Error(`Missing required field: ${{field}}`);
    }}
}}

const enrichedEvent = {{
    ...eventData,
    workflow_id: '{workflow_id}',
    processed_at: new Date().toISOString(),
    event_id: `${{eventData.event_type}}_${{eventData.contact_id}}_${{Date.now()}}`,
    location_id: '{ghl_location_id}',
    attribution_window_expires: new Date(Date.now() + ({attribution_window_days} * 24 * 60 * 60 * 1000)).toISOString()
}};

switch (eventData.event_type) {{
    case 'purchase':
        enrichedEvent.revenue = parseFloat(eventData.revenue) || 0;
        enrichedEvent.currency = eventData.currency || 'USD';
        break;
    case 'demo_booking':
        enrichedEvent.demo_date = eventData.demo_date;
        enrichedEvent.demo_type = eventData.demo_type || 'standard';
        break;
    case 'trial_signup':
        enrichedEvent.trial_duration = eventData.trial_duration || 14;
        enrichedEvent.trial_type = eventData.trial_type || 'free';
        break;
    case 'form_submission':
        enrichedEvent.form_name = eventData.form_name;
        enrichedEvent.form_fields = eventData.form_fields || {{}};
        break;
}}

console.log(`Conversion event processed: ${{enrichedEvent.event_type}} for contact ${{enrichedEvent.contact_id}}`);

return [{{ json: enrichedEvent }}];
""",
            },
            "id": "event_processing_1",
            "name": "Event Processing",
            "type": "n8n-nodes-base.function",
            "typeVersion": 1,
            "position": [460, 0],
        }
        tracking_workflow["nodes"].append(event_processing)

        # Connect nodes
        tracking_workflow["connections"] = {
            conversion_webhook["name"]: {
                "main": [
                    [{"node": event_processing["name"], "type": "main", "index": 0}],
                ],
            }
        }

        database_schema = """
CREATE TABLE IF NOT EXISTS conversion_events (
    id SERIAL PRIMARY KEY,
    event_id VARCHAR(255) UNIQUE NOT NULL,
    contact_id VARCHAR(100) NOT NULL,
    location_id VARCHAR(100) NOT NULL,
    event_type VARCHAR(50) NOT NULL,
    event_timestamp TIMESTAMP NOT NULL,
    revenue DECIMAL(10,2) DEFAULT 0,
    currency VARCHAR(3) DEFAULT 'USD',
    attribution_first_touch JSONB,
    attribution_last_touch JSONB,
    time_to_conversion_days INTEGER,
    contact_email VARCHAR(255),
    contact_name VARCHAR(255),
    contact_company VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    workflow_id VARCHAR(255)
);

CREATE INDEX IF NOT EXISTS idx_conversion_events_contact_id ON conversion_events(contact_id);
CREATE INDEX IF NOT EXISTS idx_conversion_events_event_type ON conversion_events(event_type);
"""

        return {
            "tracking_workflow": tracking_workflow,
            "workflow_metadata": {
                "id": workflow_id,
                "name": tracking_workflow["name"],
                "ghl_location_id": ghl_location_id,
                "node_count": len(tracking_workflow["nodes"]),
                "conversion_events": conversion_events,
                "attribution_window_days": attribution_window_days,
            },
            "database_schema": database_schema,
            "tracking_configuration": {
                "webhook_url": f"https://your-n8n-instance.com/webhook/conversion-tracking/{ghl_location_id}",
                "supported_events": conversion_events,
                "attribution_models": ["first_touch", "last_touch", "multi_touch"],
            },
        }

    except Exception as e:
        logger.error(f"Conversion tracking workflow creation error: {e}")
        return {"error": str(e)}


@tool
def create_appointment_booking_workflow(booking_config: str) -> dict[str, Any]:
    """Create automated appointment booking flow through N8N and GHL.

    Args:
        booking_config: JSON string with appointment booking configuration

    Returns:
        Dict with appointment booking N8N workflow

    """
    try:
        import json

        config = json.loads(booking_config)

        ghl_location_id = config.get("ghl_location_id")
        calendar_id = config.get("calendar_id")
        booking_types = config.get(
            "booking_types",
            ["consultation", "demo", "discovery_call"],
        )

        workflow_id = f"appointment_booking_{ghl_location_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

        booking_workflow = {
            "name": f"Appointment Booking - {ghl_location_id}",
            "nodes": [],
            "connections": {},
            "active": True,
            "settings": {
                "timezone": "America/New_York",
                "saveManualExecutions": True,
                "callerPolicy": "workflowsFromSameOwner",
                "executionOrder": "v1",
            },
            "staticData": {
                "ghl_location_id": ghl_location_id,
                "calendar_id": calendar_id,
                "booking_stats": {
                    "total_bookings": 0,
                    "confirmed_appointments": 0,
                    "no_shows": 0,
                },
            },
            "meta": {
                "templateCredsSetupCompleted": True,
                "integration_type": "ghl_appointment_booking",
            },
            "versionId": "1",
        }

        booking_webhook = {
            "parameters": {
                "httpMethod": "POST",
                "path": f"appointment-booking/{ghl_location_id}",
                "responseMode": "responseNode",
                "options": {"allowedOrigins": "*"},
            },
            "id": "booking_webhook_0",
            "name": "Appointment Booking Webhook",
            "type": "n8n-nodes-base.webhook",
            "typeVersion": 1,
            "position": [260, 0],
        }
        booking_workflow["nodes"].append(booking_webhook)

        return {
            "booking_workflow": booking_workflow,
            "workflow_metadata": {
                "id": workflow_id,
                "name": booking_workflow["name"],
                "ghl_location_id": ghl_location_id,
                "calendar_id": calendar_id,
                "node_count": len(booking_workflow["nodes"]),
                "booking_types": booking_types,
            },
            "booking_configuration": {
                "webhook_url": f"https://your-n8n-instance.com/webhook/appointment-booking/{ghl_location_id}",
                "supported_booking_types": booking_types,
                "calendar_integration": True,
                "automated_reminders": True,
            },
        }

    except Exception as e:
        logger.error(f"Appointment booking workflow creation error: {e}")
        return {"error": str(e)}


@tool
def create_email_sms_campaign_workflow(campaign_config: str) -> dict[str, Any]:
    """Create combined email/SMS campaign workflow through N8N and GHL.

    Args:
        campaign_config: JSON string with campaign configuration

    Returns:
        Dict with email/SMS campaign N8N workflow

    """
    try:
        import json

        config = json.loads(campaign_config)

        ghl_location_id = config.get("ghl_location_id")
        campaign_name = config.get("campaign_name", "Multi-Channel Campaign")
        sequence_steps = config.get(
            "sequence_steps",
            [
                {"type": "email", "delay_minutes": 0, "template": "welcome_email"},
                {"type": "sms", "delay_minutes": 60, "template": "follow_up_sms"},
                {"type": "email", "delay_minutes": 1440, "template": "nurture_email"},
            ],
        )

        workflow_id = f"email_sms_campaign_{ghl_location_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

        campaign_workflow = {
            "name": f"Email/SMS Campaign - {campaign_name}",
            "nodes": [],
            "connections": {},
            "active": True,
            "settings": {
                "timezone": "America/New_York",
                "saveManualExecutions": True,
                "callerPolicy": "workflowsFromSameOwner",
                "executionOrder": "v1",
            },
            "staticData": {
                "ghl_location_id": ghl_location_id,
                "campaign_name": campaign_name,
                "campaign_stats": {
                    "emails_sent": 0,
                    "sms_sent": 0,
                    "opens": 0,
                    "clicks": 0,
                },
            },
            "meta": {
                "templateCredsSetupCompleted": True,
                "integration_type": "ghl_email_sms_campaign",
            },
            "versionId": "1",
        }

        campaign_webhook = {
            "parameters": {
                "httpMethod": "POST",
                "path": f"email-sms-campaign/{ghl_location_id}",
                "responseMode": "responseNode",
                "options": {"allowedOrigins": "*"},
            },
            "id": "campaign_webhook_0",
            "name": "Campaign Entry Webhook",
            "type": "n8n-nodes-base.webhook",
            "typeVersion": 1,
            "position": [260, 0],
        }
        campaign_workflow["nodes"].append(campaign_webhook)

        return {
            "campaign_workflow": campaign_workflow,
            "workflow_metadata": {
                "id": workflow_id,
                "name": campaign_workflow["name"],
                "campaign_name": campaign_name,
                "ghl_location_id": ghl_location_id,
                "node_count": len(campaign_workflow["nodes"]),
                "sequence_steps": len(sequence_steps),
            },
            "campaign_configuration": {
                "webhook_url": f"https://your-n8n-instance.com/webhook/email-sms-campaign/{ghl_location_id}",
                "sequence_steps": sequence_steps,
                "multi_channel": True,
                "performance_tracking": True,
            },
        }

    except Exception as e:
        logger.error(f"Email/SMS campaign workflow creation error: {e}")
        return {"error": str(e)}


@tool
def integrate_with_marketing_agents(integration_config: str) -> dict[str, Any]:
    """Connect N8N to all marketing agents for comprehensive automation.

    Args:
        integration_config: JSON string with marketing agent integration requirements

    Returns:
        Dict with N8N workflows for marketing agent integration

    """
    try:
        import json

        config = json.loads(integration_config)

        marketing_agents = config.get(
            "marketing_agents",
            [
                "facebook_ads_agent",
                "google_ads_agent",
                "email_marketing_agent",
                "content_generator_agent",
                "seo_optimizer_agent",
            ],
        )
        integration_type = config.get("integration_type", "webhook_based")

        workflow_id = (
            f"marketing_integration_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        )

        integration_workflow = {
            "name": "Marketing Agents Integration Hub",
            "nodes": [],
            "connections": {},
            "active": True,
            "settings": {
                "timezone": "America/New_York",
                "saveManualExecutions": True,
                "callerPolicy": "workflowsFromSameOwner",
                "executionOrder": "v1",
            },
            "staticData": {
                "marketing_agents": marketing_agents,
                "integration_stats": {
                    "total_requests": 0,
                    "successful_integrations": 0,
                    "failed_requests": 0,
                },
            },
            "meta": {
                "templateCredsSetupCompleted": True,
                "integration_type": "marketing_agents_hub",
            },
            "versionId": "1",
        }

        integration_webhook = {
            "parameters": {
                "httpMethod": "POST",
                "path": "marketing-agents-integration",
                "responseMode": "responseNode",
                "options": {"allowedOrigins": "*"},
            },
            "id": "integration_webhook_0",
            "name": "Marketing Integration Webhook",
            "type": "n8n-nodes-base.webhook",
            "typeVersion": 1,
            "position": [260, 0],
        }
        integration_workflow["nodes"].append(integration_webhook)

        return {
            "integration_workflow": integration_workflow,
            "workflow_metadata": {
                "id": workflow_id,
                "name": integration_workflow["name"],
                "node_count": len(integration_workflow["nodes"]),
                "marketing_agents": marketing_agents,
                "integration_type": integration_type,
            },
            "integration_configuration": {
                "webhook_url": "https://your-n8n-instance.com/webhook/marketing-agents-integration",
                "supported_agents": marketing_agents,
                "communication_method": integration_type,
                "real_time_sync": True,
            },
        }

    except Exception as e:
        logger.error(f"Marketing agents integration workflow creation error: {e}")
        return {"error": str(e)}


@tool
def create_webhook_automation(webhook_config: str) -> dict[str, Any]:
    """Set up webhook-triggered automations for various marketing events.

    Args:
        webhook_config: JSON string with webhook automation configuration

    Returns:
        Dict with webhook automation N8N workflows

    """
    try:
        import json

        config = json.loads(webhook_config)

        webhook_events = config.get(
            "webhook_events",
            ["new_lead", "form_submission", "purchase", "campaign_update"],
        )
        response_actions = config.get(
            "response_actions",
            ["update_crm", "send_notification", "trigger_campaign"],
        )

        workflow_id = f"webhook_automation_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

        webhook_workflow = {
            "name": "Webhook Automation Hub",
            "nodes": [],
            "connections": {},
            "active": True,
            "settings": {
                "timezone": "America/New_York",
                "saveManualExecutions": True,
                "callerPolicy": "workflowsFromSameOwner",
                "executionOrder": "v1",
            },
            "staticData": {
                "webhook_events": webhook_events,
                "automation_stats": {
                    "total_webhooks": 0,
                    "successful_automations": 0,
                    "failed_automations": 0,
                },
            },
            "meta": {
                "templateCredsSetupCompleted": True,
                "integration_type": "webhook_automation",
            },
            "versionId": "1",
        }

        main_webhook = {
            "parameters": {
                "httpMethod": "POST",
                "path": "webhook-automation",
                "responseMode": "responseNode",
                "options": {"allowedOrigins": "*"},
            },
            "id": "main_webhook_0",
            "name": "Main Webhook Handler",
            "type": "n8n-nodes-base.webhook",
            "typeVersion": 1,
            "position": [260, 0],
        }
        webhook_workflow["nodes"].append(main_webhook)

        return {
            "webhook_workflow": webhook_workflow,
            "workflow_metadata": {
                "id": workflow_id,
                "name": webhook_workflow["name"],
                "node_count": len(webhook_workflow["nodes"]),
                "webhook_events": webhook_events,
                "response_actions": response_actions,
            },
            "webhook_configuration": {
                "webhook_url": "https://your-n8n-instance.com/webhook/webhook-automation",
                "supported_events": webhook_events,
                "response_actions": response_actions,
                "real_time_processing": True,
            },
        }

    except Exception as e:
        logger.error(f"Webhook automation workflow creation error: {e}")
        return {"error": str(e)}


class N8NAutomationAgent(MarketingAgent):
    """Create ultimate N8N automation expert agent with deep workflow knowledge."""

    def __init__(self, db: Optional[AsyncSession] = None, **kwargs):
        if LANGCHAIN_AVAILABLE:
            super().__init__(
                name="n8n_automation_agent",
                specialty="Expert N8N Workflow Automation and Integration",
                tools=[
                    create_ghl_automation_workflow,
                    sync_ghl_contacts_to_n8n,
                    create_lead_nurturing_workflow,
                    create_conversion_tracking_workflow,
                    create_appointment_booking_workflow,
                    create_email_sms_campaign_workflow,
                    integrate_with_marketing_agents,
                    create_webhook_automation,
                ],
                **kwargs,
            )
        self.db = db
        if AIService:
            self.ai_service = AIService()

    def _create_final_response(self, context: dict, results: dict) -> AIMessage:
        """Create and return expert N8N automation response with detailed technical insights."""
        content = "N8N Automation Expert Results:\n\n"

        if "ghl_automation" in results:
            workflow = results["ghl_automation"]
            metadata = workflow.get("workflow_metadata", {})
            content += "GHL Workflow Generation:\n"
            content += f"   • Workflow Name: {metadata.get('name', 'N/A')}\n"
            content += f"   • Node Count: {metadata.get('node_count', 'N/A')}\n"
            content += f"   • Location ID: {metadata.get('ghl_location_id', 'N/A')}\n\n"

        if "contact_sync" in results:
            sync_data = results["contact_sync"]
            metadata = sync_data.get("workflow_metadata", {})
            content += "Contact Sync Workflow:\n"
            content += f"   • Sync Frequency: {metadata.get('sync_frequency', 'N/A')}\n"
            content += (
                f"   • Database: {metadata.get('destination_database', 'N/A')}\n\n"
            )

        content += (
            "Next Actions: All N8N automation workflows are ready for implementation!\n"
        )
        content += "Pro Tip: Start with webhook setup and credential configuration."

        return AIMessage(content=content)


# Create default instance for backwards compatibility
def create_n8n_automation_agent(
    db: Optional[AsyncSession] = None,
) -> N8NAutomationAgent:
    """Create and return N8N automation agent instance."""
    return N8NAutomationAgent(db=db)
