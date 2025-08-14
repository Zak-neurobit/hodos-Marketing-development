"""Base test classes and utilities for API testing."""
import json
from datetime import datetime, timedelta
from typing import Any, Dict, Optional

import pytest
from httpx import AsyncClient
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from models.user import User
from models.workspace import Workspace


class APITestBase:
    """Base class for API endpoint testing."""
    
    @pytest.fixture(autouse=True)
    def setup(self, client: AsyncClient, db_session: AsyncSession):
        """Setup test dependencies."""
        self.client = client
        self.db_session = db_session
    
    async def create_test_workspace(self, user: User, name: str = "Test Workspace") -> Workspace:
        """Create a test workspace."""
        workspace = Workspace(
            name=name,
            owner_id=user.id,
            settings={"currency": "USD", "timezone": "UTC"},
            created_by_id=user.id
        )
        self.db_session.add(workspace)
        await self.db_session.commit()
        await self.db_session.refresh(workspace)
        return workspace
    
    def assert_response_ok(self, response, expected_status: int = 200):
        """Assert response status and return JSON data."""
        assert response.status_code == expected_status, f"Expected {expected_status}, got {response.status_code}: {response.text}"
        if response.status_code != 204:  # No content
            return response.json()
        return None
    
    def assert_validation_error(self, response, field: str, error_type: str = None):
        """Assert validation error response."""
        assert response.status_code == 422
        data = response.json()
        assert "detail" in data
        
        # Find the field error
        field_errors = [e for e in data["detail"] if field in str(e.get("loc", []))]
        assert field_errors, f"No validation error found for field '{field}'"
        
        if error_type:
            assert any(error_type in e.get("type", "") for e in field_errors)
    
    def assert_error_response(self, response, status_code: int, detail: str = None):
        """Assert error response."""
        assert response.status_code == status_code
        data = response.json()
        assert "detail" in data
        if detail:
            assert detail in data["detail"]
    
    def assert_paginated_response(self, data: dict, expected_items: int = None):
        """Assert paginated response structure."""
        assert "items" in data
        assert "total" in data
        assert "page" in data
        assert "pages" in data
        assert "size" in data
        
        if expected_items is not None:
            assert len(data["items"]) == expected_items
            assert data["total"] >= expected_items
    
    async def assert_rate_limited(self, endpoint: str, auth_headers: dict, limit: int = 100):
        """Test rate limiting on an endpoint."""
        # Make requests up to the limit
        for i in range(limit):
            response = await self.client.get(endpoint, headers=auth_headers)
            if response.status_code == 429:
                # Rate limited before reaching the limit
                return
        
        # Should be rate limited on the next request
        response = await self.client.get(endpoint, headers=auth_headers)
        assert response.status_code == 429
        assert "detail" in response.json()
        assert "rate limit" in response.json()["detail"].lower()


class TestDataFactory:
    """Factory for creating test data."""
    
    @staticmethod
    def campaign_data(workspace_id: str, **kwargs) -> dict:
        """Create campaign test data."""
        data = {
            "name": "Test Campaign",
            "workspace_id": workspace_id,
            "platforms": ["facebook", "google"],
            "budget": {
                "total": 10000,
                "daily": 500,
                "currency": "USD"
            },
            "schedule": {
                "start_date": datetime.utcnow().isoformat(),
                "end_date": (datetime.utcnow() + timedelta(days=30)).isoformat(),
                "timezone": "UTC"
            },
            "targeting": {
                "demographics": {
                    "age_min": 18,
                    "age_max": 65,
                    "genders": ["all"]
                },
                "locations": [{
                    "country": "US",
                    "cities": ["New York", "Los Angeles"]
                }],
                "interests": ["technology", "marketing"]
            },
            "creative": {
                "ad_format": "image",
                "primary_text": "Check out our amazing product!",
                "headline": "Limited Time Offer",
                "call_to_action": "LEARN_MORE"
            }
        }
        data.update(kwargs)
        return data
    
    @staticmethod
    def ai_content_data(**kwargs) -> dict:
        """Create AI content generation test data."""
        data = {
            "content_type": "social_post",
            "platform": "facebook",
            "prompt": "Create an engaging post about our new product launch",
            "parameters": {
                "tone": "professional",
                "length": "medium",
                "include_hashtags": True,
                "include_emojis": False
            },
            "brand_voice": {
                "personality": ["innovative", "friendly"],
                "avoid_words": ["cheap", "discount"],
                "key_messages": ["quality", "innovation"]
            }
        }
        data.update(kwargs)
        return data
    
    @staticmethod
    def platform_integration_data(**kwargs) -> dict:
        """Create platform integration test data."""
        data = {
            "platform": "facebook",
            "account_name": "Test Account",
            "credentials": {
                "access_token": "test_token_123",
                "account_id": "test_account_456"
            },
            "settings": {
                "sync_frequency": "hourly",
                "auto_optimization": True,
                "notification_preferences": {
                    "email": True,
                    "webhook": False
                }
            }
        }
        data.update(kwargs)
        return data
    
    @staticmethod
    def billing_data(**kwargs) -> dict:
        """Create billing test data."""
        data = {
            "payment_method": {
                "type": "card",
                "card_number": "4242424242424242",
                "exp_month": 12,
                "exp_year": 2025,
                "cvc": "123",
                "billing_address": {
                    "line1": "123 Test St",
                    "city": "New York",
                    "state": "NY",
                    "postal_code": "10001",
                    "country": "US"
                }
            },
            "subscription_plan": "professional",
            "billing_cycle": "monthly"
        }
        data.update(kwargs)
        return data
    
    @staticmethod
    def analytics_query_data(**kwargs) -> dict:
        """Create analytics query test data."""
        data = {
            "metrics": ["impressions", "clicks", "conversions", "spend"],
            "dimensions": ["platform", "campaign", "date"],
            "date_range": {
                "start": (datetime.utcnow() - timedelta(days=30)).isoformat(),
                "end": datetime.utcnow().isoformat()
            },
            "filters": {
                "platforms": ["facebook", "google"],
                "min_spend": 100
            },
            "granularity": "daily"
        }
        data.update(kwargs)
        return data


class MockResponseGenerator:
    """Generate mock responses for testing."""
    
    @staticmethod
    def platform_response(platform: str, status: str = "connected") -> dict:
        """Generate mock platform API response."""
        return {
            "platform": platform,
            "status": status,
            "account": {
                "id": f"{platform}_12345",
                "name": f"Test {platform.title()} Account",
                "currency": "USD",
                "timezone": "America/New_York"
            },
            "metrics": {
                "campaigns": 15,
                "active_ads": 42,
                "total_spend": 5234.56,
                "last_sync": datetime.utcnow().isoformat()
            }
        }
    
    @staticmethod
    def ai_response(content_type: str) -> dict:
        """Generate mock AI content response."""
        responses = {
            "social_post": {
                "content": "🚀 Exciting news! We're launching our revolutionary new product that will transform how you work. Join thousands of satisfied customers who have already made the switch. #Innovation #ProductLaunch",
                "metadata": {
                    "tone_score": 0.85,
                    "readability_score": 8.2,
                    "engagement_prediction": 0.72
                }
            },
            "email_subject": {
                "content": "Don't Miss Out: Exclusive Offer Inside Just for You",
                "alternatives": [
                    "Your Special Invitation Awaits - Open Now",
                    "Limited Time: Save 30% on Your Next Purchase"
                ]
            },
            "ad_copy": {
                "headline": "Transform Your Business Today",
                "description": "Discover the tools that leading companies use to stay ahead. Start your free trial.",
                "call_to_action": "Start Free Trial"
            }
        }
        return responses.get(content_type, {"content": "Generated content"})
    
    @staticmethod
    def analytics_response() -> dict:
        """Generate mock analytics response."""
        return {
            "summary": {
                "total_impressions": 1234567,
                "total_clicks": 45678,
                "total_conversions": 1234,
                "total_spend": 12345.67,
                "ctr": 3.7,
                "cpc": 0.27,
                "roas": 4.2
            },
            "data": [
                {
                    "date": "2024-01-15",
                    "platform": "facebook",
                    "impressions": 50000,
                    "clicks": 1850,
                    "conversions": 45,
                    "spend": 450.50
                },
                {
                    "date": "2024-01-15",
                    "platform": "google",
                    "impressions": 75000,
                    "clicks": 2250,
                    "conversions": 68,
                    "spend": 580.25
                }
            ],
            "charts": {
                "trend": "increasing",
                "best_performing": "google",
                "optimization_suggestions": [
                    "Increase budget for high-performing Google campaigns",
                    "A/B test new creative for Facebook ads"
                ]
            }
        }