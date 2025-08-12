"""
OpenAPI/Swagger Configuration
Comprehensive API documentation with examples and schemas
"""

from typing import Dict, Any, List, Optional
from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi
from fastapi.openapi.docs import get_swagger_ui_html, get_redoc_html
from pydantic import BaseModel
import json
from datetime import datetime


class OpenAPIConfig:
    """OpenAPI documentation configuration."""
    
    @staticmethod
    def custom_openapi(app: FastAPI) -> Dict[str, Any]:
        """Generate custom OpenAPI schema with enhanced documentation."""
        if app.openapi_schema:
            return app.openapi_schema
        
        openapi_schema = get_openapi(
            title="HODOS Marketing Platform API",
            version="1.0.0",
            description="""
# HODOS Marketing Platform API

## Overview
HODOS is an AI-powered marketing automation platform that combines CrewAI agents with advanced ML models to deliver comprehensive marketing solutions.

## Key Features
- 🤖 **AI-Powered Content Generation** - CrewAI agents for all content types
- 📊 **Predictive Analytics** - ML models for conversion, CTR, LTV, and churn prediction
- 🎯 **Multi-Channel Campaigns** - Support for 15+ marketing channels
- 🔄 **Marketing Automation** - Automated workflows with AI optimization
- 📈 **Real-time Analytics** - Comprehensive performance tracking
- 🏢 **White-Label Ready** - Full customization capabilities

## Authentication
All API endpoints require authentication using JWT tokens. Include the token in the Authorization header:
```
Authorization: Bearer <your-token>
```

## Rate Limiting
- Standard tier: 100 requests per minute
- Pro tier: 500 requests per minute
- Enterprise tier: Unlimited

## Webhooks
Subscribe to real-time events for campaign updates, conversions, and more.

## Support
- Documentation: https://docs.hodosmarketing.com
- API Status: https://status.hodosmarketing.com
- Support: support@hodosmarketing.com
            """,
            routes=app.routes,
            tags=[
                {
                    "name": "auth",
                    "description": "Authentication and authorization endpoints"
                },
                {
                    "name": "campaigns",
                    "description": "Campaign management across all channels"
                },
                {
                    "name": "ai",
                    "description": "AI content generation and optimization"
                },
                {
                    "name": "ml-predictions",
                    "description": "Machine learning predictions and insights"
                },
                {
                    "name": "analytics",
                    "description": "Performance analytics and reporting"
                },
                {
                    "name": "platforms",
                    "description": "Platform integrations (Google, Facebook, etc.)"
                },
                {
                    "name": "billing",
                    "description": "Subscription and payment management"
                },
                {
                    "name": "white-label",
                    "description": "White-label customization"
                }
            ],
            servers=[
                {
                    "url": "https://api.hodosmarketing.com",
                    "description": "Production server"
                },
                {
                    "url": "https://staging-api.hodosmarketing.com",
                    "description": "Staging server"
                },
                {
                    "url": "http://localhost:8000",
                    "description": "Development server"
                }
            ]
        )
        
        # Add custom components
        openapi_schema["components"]["securitySchemes"] = {
            "bearerAuth": {
                "type": "http",
                "scheme": "bearer",
                "bearerFormat": "JWT",
                "description": "JWT token obtained from /api/v1/auth/login"
            },
            "apiKey": {
                "type": "apiKey",
                "in": "header",
                "name": "X-API-Key",
                "description": "API key for service-to-service communication"
            }
        }
        
        # Add webhook schemas
        openapi_schema["webhooks"] = {
            "campaignStatusChanged": {
                "post": {
                    "requestBody": {
                        "description": "Campaign status change notification",
                        "content": {
                            "application/json": {
                                "schema": {
                                    "$ref": "#/components/schemas/WebhookCampaignStatus"
                                }
                            }
                        }
                    }
                }
            },
            "conversionTracked": {
                "post": {
                    "requestBody": {
                        "description": "Conversion tracking notification",
                        "content": {
                            "application/json": {
                                "schema": {
                                    "$ref": "#/components/schemas/WebhookConversion"
                                }
                            }
                        }
                    }
                }
            }
        }
        
        # Add custom response examples
        openapi_schema["components"]["examples"] = {
            "CampaignExample": {
                "value": {
                    "id": 1,
                    "name": "Summer Sale 2024",
                    "type": "multi_channel",
                    "status": "active",
                    "channels": ["google_ads", "facebook", "email"],
                    "budget": 10000,
                    "start_date": "2024-06-01",
                    "end_date": "2024-08-31"
                }
            },
            "MLPredictionExample": {
                "value": {
                    "customer_id": 123,
                    "conversion_probability": 0.78,
                    "predicted_ltv": 2500.00,
                    "churn_probability": 0.15,
                    "recommendations": [
                        "Send personalized email campaign",
                        "Offer loyalty rewards"
                    ]
                }
            }
        }
        
        # Add common error responses
        openapi_schema["components"]["responses"] = {
            "UnauthorizedError": {
                "description": "Authentication token is missing or invalid",
                "content": {
                    "application/json": {
                        "schema": {
                            "type": "object",
                            "properties": {
                                "detail": {
                                    "type": "string",
                                    "example": "Invalid authentication credentials"
                                }
                            }
                        }
                    }
                }
            },
            "NotFoundError": {
                "description": "The requested resource was not found",
                "content": {
                    "application/json": {
                        "schema": {
                            "type": "object",
                            "properties": {
                                "detail": {
                                    "type": "string",
                                    "example": "Resource not found"
                                }
                            }
                        }
                    }
                }
            },
            "ValidationError": {
                "description": "Input validation error",
                "content": {
                    "application/json": {
                        "schema": {
                            "type": "object",
                            "properties": {
                                "detail": {
                                    "type": "array",
                                    "items": {
                                        "type": "object",
                                        "properties": {
                                            "loc": {
                                                "type": "array",
                                                "items": {"type": "string"}
                                            },
                                            "msg": {"type": "string"},
                                            "type": {"type": "string"}
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
        
        # Apply security globally
        for path in openapi_schema["paths"].values():
            for operation in path.values():
                if isinstance(operation, dict) and "security" not in operation:
                    operation["security"] = [{"bearerAuth": []}]
        
        app.openapi_schema = openapi_schema
        return app.openapi_schema
    
    @staticmethod
    def get_custom_swagger_ui_html(
        *,
        openapi_url: str,
        title: str,
        oauth2_redirect_url: Optional[str] = None,
        swagger_js_url: str = "https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui-bundle.js",
        swagger_css_url: str = "https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui.css",
        swagger_favicon_url: str = "https://fastapi.tiangolo.com/img/favicon.png"
    ) -> str:
        """Generate custom Swagger UI with branding."""
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <link type="text/css" rel="stylesheet" href="{swagger_css_url}">
            <link rel="icon" href="{swagger_favicon_url}">
            <title>{title}</title>
            <style>
                .swagger-ui .topbar {{
                    background-color: #1a1a2e !important;
                }}
                .swagger-ui .topbar .download-url-wrapper {{
                    display: none !important;
                }}
                .swagger-ui .info .title {{
                    color: #16213e;
                }}
                .swagger-ui .scheme-container {{
                    background-color: #f5f5f5;
                    padding: 15px;
                    border-radius: 5px;
                }}
                .swagger-ui select {{
                    padding: 5px;
                    border-radius: 3px;
                }}
            </style>
        </head>
        <body>
            <div id="swagger-ui"></div>
            <script src="{swagger_js_url}"></script>
            <script>
            const ui = SwaggerUIBundle({{
                url: '{openapi_url}',
                dom_id: '#swagger-ui',
                presets: [
                    SwaggerUIBundle.presets.apis,
                    SwaggerUIBundle.SwaggerUIStandalonePreset
                ],
                layout: "BaseLayout",
                deepLinking: true,
                showExtensions: true,
                showCommonExtensions: true,
                persistAuthorization: true,
                docExpansion: "list",
                filter: true,
                tryItOutEnabled: true,
                supportedSubmitMethods: ['get', 'put', 'post', 'delete', 'options', 'head', 'patch'],
                onComplete: () => {{
                    console.log("Swagger UI loaded");
                }}
            }})
            </script>
        </body>
        </html>
        """
        return html


# Schema models for webhooks
class WebhookCampaignStatus(BaseModel):
    """Webhook payload for campaign status changes."""
    event_type: str = "campaign.status_changed"
    timestamp: datetime
    campaign_id: int
    campaign_name: str
    old_status: str
    new_status: str
    reason: Optional[str] = None


class WebhookConversion(BaseModel):
    """Webhook payload for conversion tracking."""
    event_type: str = "conversion.tracked"
    timestamp: datetime
    campaign_id: int
    customer_id: int
    conversion_type: str
    value: float
    attribution_data: Dict[str, Any]


# API documentation helper functions
def generate_postman_collection(app: FastAPI) -> Dict[str, Any]:
    """Generate Postman collection from OpenAPI schema."""
    openapi_schema = app.openapi_schema or OpenAPIConfig.custom_openapi(app)
    
    collection = {
        "info": {
            "name": openapi_schema["info"]["title"],
            "description": openapi_schema["info"]["description"],
            "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json"
        },
        "item": [],
        "auth": {
            "type": "bearer",
            "bearer": [
                {
                    "key": "token",
                    "value": "{{auth_token}}",
                    "type": "string"
                }
            ]
        },
        "variable": [
            {
                "key": "base_url",
                "value": "http://localhost:8000",
                "type": "string"
            },
            {
                "key": "auth_token",
                "value": "",
                "type": "string"
            }
        ]
    }
    
    # Group endpoints by tags
    tag_groups = {}
    for path, path_data in openapi_schema["paths"].items():
        for method, operation in path_data.items():
            if isinstance(operation, dict) and "tags" in operation:
                tag = operation["tags"][0] if operation["tags"] else "default"
                if tag not in tag_groups:
                    tag_groups[tag] = []
                
                # Create Postman request
                request = {
                    "name": operation.get("summary", f"{method.upper()} {path}"),
                    "request": {
                        "method": method.upper(),
                        "header": [
                            {
                                "key": "Content-Type",
                                "value": "application/json",
                                "type": "text"
                            }
                        ],
                        "url": {
                            "raw": "{{base_url}}" + path,
                            "host": ["{{base_url}}"],
                            "path": path.strip("/").split("/")
                        }
                    }
                }
                
                # Add request body if present
                if "requestBody" in operation:
                    content = operation["requestBody"].get("content", {})
                    if "application/json" in content:
                        schema = content["application/json"].get("schema", {})
                        # Generate example from schema
                        request["request"]["body"] = {
                            "mode": "raw",
                            "raw": json.dumps(generate_example_from_schema(schema), indent=2),
                            "options": {
                                "raw": {
                                    "language": "json"
                                }
                            }
                        }
                
                tag_groups[tag].append(request)
    
    # Create folders for each tag
    for tag, requests in tag_groups.items():
        folder = {
            "name": tag.replace("-", " ").title(),
            "item": requests
        }
        collection["item"].append(folder)
    
    return collection


def generate_example_from_schema(schema: Dict[str, Any]) -> Any:
    """Generate example data from JSON schema."""
    if "$ref" in schema:
        # Handle references (simplified)
        return {}
    
    schema_type = schema.get("type", "object")
    
    if schema_type == "object":
        example = {}
        properties = schema.get("properties", {})
        for prop_name, prop_schema in properties.items():
            example[prop_name] = generate_example_from_schema(prop_schema)
        return example
    elif schema_type == "array":
        items_schema = schema.get("items", {})
        return [generate_example_from_schema(items_schema)]
    elif schema_type == "string":
        if "example" in schema:
            return schema["example"]
        elif "enum" in schema:
            return schema["enum"][0]
        elif "format" in schema:
            if schema["format"] == "email":
                return "user@example.com"
            elif schema["format"] == "date":
                return "2024-01-01"
            elif schema["format"] == "date-time":
                return "2024-01-01T00:00:00Z"
            elif schema["format"] == "uuid":
                return "123e4567-e89b-12d3-a456-426614174000"
        return "string"
    elif schema_type == "number":
        return schema.get("example", 0.0)
    elif schema_type == "integer":
        return schema.get("example", 0)
    elif schema_type == "boolean":
        return schema.get("example", True)
    else:
        return None


def generate_api_client_sdk(app: FastAPI, language: str = "python") -> str:
    """Generate API client SDK code."""
    openapi_schema = app.openapi_schema or OpenAPIConfig.custom_openapi(app)
    
    if language == "python":
        return generate_python_sdk(openapi_schema)
    elif language == "javascript":
        return generate_javascript_sdk(openapi_schema)
    elif language == "typescript":
        return generate_typescript_sdk(openapi_schema)
    else:
        raise ValueError(f"Unsupported language: {language}")


def generate_python_sdk(schema: Dict[str, Any]) -> str:
    """Generate Python SDK code."""
    sdk_code = '''"""
HODOS Marketing Platform Python SDK
Auto-generated from OpenAPI specification
"""

import requests
from typing import Dict, Any, Optional, List
from urllib.parse import urljoin


class HODOSClient:
    """HODOS Marketing Platform API Client."""
    
    def __init__(self, base_url: str = "https://api.hodosmarketing.com", api_key: Optional[str] = None):
        self.base_url = base_url.rstrip("/")
        self.session = requests.Session()
        if api_key:
            self.session.headers["Authorization"] = f"Bearer {api_key}"
        self.session.headers["Content-Type"] = "application/json"
    
    def _request(self, method: str, endpoint: str, **kwargs) -> Dict[str, Any]:
        """Make HTTP request to API."""
        url = urljoin(self.base_url, endpoint)
        response = self.session.request(method, url, **kwargs)
        response.raise_for_status()
        return response.json()
    
    # Authentication
    def login(self, email: str, password: str) -> Dict[str, Any]:
        """Login and obtain JWT token."""
        data = {"email": email, "password": password}
        result = self._request("POST", "/api/v1/auth/login", json=data)
        if "access_token" in result:
            self.session.headers["Authorization"] = f"Bearer {result['access_token']}"
        return result
    
    # Campaign Management
    def list_campaigns(self, skip: int = 0, limit: int = 100) -> List[Dict[str, Any]]:
        """List all campaigns."""
        params = {"skip": skip, "limit": limit}
        return self._request("GET", "/api/v1/campaigns", params=params)
    
    def create_campaign(self, campaign_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new campaign."""
        return self._request("POST", "/api/v1/campaigns", json=campaign_data)
    
    def get_campaign(self, campaign_id: int) -> Dict[str, Any]:
        """Get campaign details."""
        return self._request("GET", f"/api/v1/campaigns/{campaign_id}")
    
    # ML Predictions
    def predict_conversion(self, customer_id: int, campaign_data: Optional[Dict] = None) -> Dict[str, Any]:
        """Predict conversion probability."""
        data = {"customer_id": customer_id, "campaign_data": campaign_data}
        return self._request("POST", "/api/v1/ml/predict/conversion", json=data)
    
    def predict_ltv(self, customer_id: int) -> Dict[str, Any]:
        """Predict customer lifetime value."""
        data = {"customer_id": customer_id}
        return self._request("POST", "/api/v1/ml/predict/ltv", json=data)
    
    def predict_churn(self, customer_id: int) -> Dict[str, Any]:
        """Predict churn probability."""
        data = {"customer_id": customer_id}
        return self._request("POST", "/api/v1/ml/predict/churn", json=data)
    
    def optimize_budget(self, total_budget: float, channels: Optional[List[str]] = None) -> Dict[str, Any]:
        """Get optimal budget allocation."""
        data = {"total_budget": total_budget, "channels": channels}
        return self._request("POST", "/api/v1/ml/optimize/budget", json=data)
'''
    
    return sdk_code


def generate_javascript_sdk(schema: Dict[str, Any]) -> str:
    """Generate JavaScript SDK code."""
    sdk_code = '''/**
 * HODOS Marketing Platform JavaScript SDK
 * Auto-generated from OpenAPI specification
 */

class HODOSClient {
    constructor(baseUrl = 'https://api.hodosmarketing.com', apiKey = null) {
        this.baseUrl = baseUrl.replace(/\/$/, '');
        this.headers = {
            'Content-Type': 'application/json'
        };
        if (apiKey) {
            this.headers['Authorization'] = `Bearer ${apiKey}`;
        }
    }
    
    async request(method, endpoint, options = {}) {
        const url = `${this.baseUrl}${endpoint}`;
        const config = {
            method,
            headers: this.headers,
            ...options
        };
        
        if (options.body) {
            config.body = JSON.stringify(options.body);
        }
        
        const response = await fetch(url, config);
        if (!response.ok) {
            throw new Error(`API request failed: ${response.statusText}`);
        }
        return response.json();
    }
    
    // Authentication
    async login(email, password) {
        const result = await this.request('POST', '/api/v1/auth/login', {
            body: { email, password }
        });
        if (result.access_token) {
            this.headers['Authorization'] = `Bearer ${result.access_token}`;
        }
        return result;
    }
    
    // Campaign Management
    async listCampaigns(skip = 0, limit = 100) {
        const params = new URLSearchParams({ skip, limit });
        return this.request('GET', `/api/v1/campaigns?${params}`);
    }
    
    async createCampaign(campaignData) {
        return this.request('POST', '/api/v1/campaigns', {
            body: campaignData
        });
    }
    
    async getCampaign(campaignId) {
        return this.request('GET', `/api/v1/campaigns/${campaignId}`);
    }
    
    // ML Predictions
    async predictConversion(customerId, campaignData = null) {
        return this.request('POST', '/api/v1/ml/predict/conversion', {
            body: { customer_id: customerId, campaign_data: campaignData }
        });
    }
    
    async predictLTV(customerId) {
        return this.request('POST', '/api/v1/ml/predict/ltv', {
            body: { customer_id: customerId }
        });
    }
    
    async predictChurn(customerId) {
        return this.request('POST', '/api/v1/ml/predict/churn', {
            body: { customer_id: customerId }
        });
    }
    
    async optimizeBudget(totalBudget, channels = null) {
        return this.request('POST', '/api/v1/ml/optimize/budget', {
            body: { total_budget: totalBudget, channels }
        });
    }
}

export default HODOSClient;
'''
    
    return sdk_code


def generate_typescript_sdk(schema: Dict[str, Any]) -> str:
    """Generate TypeScript SDK code."""
    sdk_code = '''/**
 * HODOS Marketing Platform TypeScript SDK
 * Auto-generated from OpenAPI specification
 */

export interface Campaign {
    id: number;
    name: string;
    type: string;
    status: string;
    channels: string[];
    budget: number;
    start_date: string;
    end_date: string;
}

export interface ConversionPrediction {
    customer_id: number;
    conversion_probability: number;
    will_convert: boolean;
    confidence: string;
    factors: Record<string, any>;
}

export interface LTVPrediction {
    customer_id: number;
    predicted_ltv: number;
    confidence_interval: {
        lower: number;
        upper: number;
    };
    ltv_segment: string;
}

export interface ChurnPrediction {
    customer_id: number;
    churn_probability: number;
    churn_risk: string;
    risk_factors: string[];
    retention_actions: string[];
}

export interface BudgetOptimization {
    total_budget: number;
    allocations: Record<string, {
        percentage: number;
        budget: number;
        confidence: number;
    }>;
    expected_performance: {
        total_revenue: number;
        total_roi: number;
        total_conversions: number;
    };
}

export class HODOSClient {
    private baseUrl: string;
    private headers: Record<string, string>;
    
    constructor(baseUrl: string = 'https://api.hodosmarketing.com', apiKey?: string) {
        this.baseUrl = baseUrl.replace(/\/$/, '');
        this.headers = {
            'Content-Type': 'application/json'
        };
        if (apiKey) {
            this.headers['Authorization'] = `Bearer ${apiKey}`;
        }
    }
    
    private async request<T>(method: string, endpoint: string, options?: RequestInit): Promise<T> {
        const url = `${this.baseUrl}${endpoint}`;
        const config: RequestInit = {
            method,
            headers: this.headers,
            ...options
        };
        
        const response = await fetch(url, config);
        if (!response.ok) {
            throw new Error(`API request failed: ${response.statusText}`);
        }
        return response.json();
    }
    
    // Authentication
    async login(email: string, password: string): Promise<{ access_token: string }> {
        const result = await this.request<{ access_token: string }>('POST', '/api/v1/auth/login', {
            body: JSON.stringify({ email, password })
        });
        if (result.access_token) {
            this.headers['Authorization'] = `Bearer ${result.access_token}`;
        }
        return result;
    }
    
    // Campaign Management
    async listCampaigns(skip: number = 0, limit: number = 100): Promise<Campaign[]> {
        const params = new URLSearchParams({ skip: skip.toString(), limit: limit.toString() });
        return this.request<Campaign[]>('GET', `/api/v1/campaigns?${params}`);
    }
    
    async createCampaign(campaignData: Partial<Campaign>): Promise<Campaign> {
        return this.request<Campaign>('POST', '/api/v1/campaigns', {
            body: JSON.stringify(campaignData)
        });
    }
    
    async getCampaign(campaignId: number): Promise<Campaign> {
        return this.request<Campaign>('GET', `/api/v1/campaigns/${campaignId}`);
    }
    
    // ML Predictions
    async predictConversion(customerId: number, campaignData?: any): Promise<ConversionPrediction> {
        return this.request<ConversionPrediction>('POST', '/api/v1/ml/predict/conversion', {
            body: JSON.stringify({ customer_id: customerId, campaign_data: campaignData })
        });
    }
    
    async predictLTV(customerId: number): Promise<LTVPrediction> {
        return this.request<LTVPrediction>('POST', '/api/v1/ml/predict/ltv', {
            body: JSON.stringify({ customer_id: customerId })
        });
    }
    
    async predictChurn(customerId: number): Promise<ChurnPrediction> {
        return this.request<ChurnPrediction>('POST', '/api/v1/ml/predict/churn', {
            body: JSON.stringify({ customer_id: customerId })
        });
    }
    
    async optimizeBudget(totalBudget: number, channels?: string[]): Promise<BudgetOptimization> {
        return this.request<BudgetOptimization>('POST', '/api/v1/ml/optimize/budget', {
            body: JSON.stringify({ total_budget: totalBudget, channels })
        });
    }
}

export default HODOSClient;
'''
    
    return sdk_code