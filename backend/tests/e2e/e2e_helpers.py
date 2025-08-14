"""End-to-End Test Helpers for HODOS Marketing.

Common utilities and fixtures for E2E testing scenarios.
"""

import asyncio
import json
import time
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple
from unittest.mock import AsyncMock, MagicMock

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ...core.config import settings
from ...models.campaign import Campaign, CampaignStatus
from ...models.ghl_integration import GHLCampaign, GHLContact
from ...models.user import User
from ...models.workspace import Workspace
from ...services.ai_generator import AIGenerator
from ...services.ghl_service import GHLService
from ..factories import (
    CampaignFactory,
    GHLCampaignFactory,
    GHLContactFactory,
    UserFactory,
    WorkspaceFactory,
)


class E2ETestHelper:
    """Helper class for End-to-End testing scenarios."""
    
    def __init__(self, client: TestClient, db: AsyncSession):
        self.client = client
        self.db = db
        self.created_resources = []
        self.mocked_services = {}
        
    async def create_test_user(self, **kwargs) -> Dict[str, Any]:
        """Create a test user with verified status."""
        user_data = {
            "email": f"e2e_user_{int(time.time())}@example.com",
            "password": "TestPassword123!",
            "full_name": "E2E Test User",
            "is_verified": True,
            **kwargs
        }
        
        # Create user via API
        response = self.client.post("/api/v1/auth/register", json=user_data)
        assert response.status_code == 201
        
        user = response.json()
        self.created_resources.append(("user", user["id"]))
        
        return user
    
    async def authenticate_user(self, email: str, password: str) -> str:
        """Authenticate user and return access token."""
        login_data = {"username": email, "password": password}
        response = self.client.post("/api/v1/auth/token", data=login_data)
        assert response.status_code == 200
        
        return response.json()["access_token"]
    
    async def create_authenticated_client(self, user_data: Optional[Dict] = None) -> Tuple[str, Dict]:
        """Create user and return authenticated headers."""
        if not user_data:
            user = await self.create_test_user()
        else:
            user = await self.create_test_user(**user_data)
            
        token = await self.authenticate_user(user["email"], "TestPassword123!")
        
        return token, user
    
    async def create_test_workspace(self, user_id: str, **kwargs) -> Dict[str, Any]:
        """Create a test workspace."""
        workspace_data = {
            "name": f"E2E Workspace {int(time.time())}",
            "description": "E2E testing workspace",
            **kwargs
        }
        
        # Get user from DB
        user_stmt = select(User).where(User.id == user_id)
        result = await self.db.execute(user_stmt)
        user = result.scalar_one()
        
        # Create workspace
        workspace = WorkspaceFactory.build(**workspace_data)
        workspace.owner_id = user.id
        
        self.db.add(workspace)
        await self.db.commit()
        await self.db.refresh(workspace)
        
        # Update user's active workspace
        user.active_workspace_id = workspace.id
        await self.db.commit()
        
        self.created_resources.append(("workspace", workspace.id))
        
        return {
            "id": str(workspace.id),
            "name": workspace.name,
            "description": workspace.description
        }
    
    async def create_test_campaign(self, workspace_id: str, **kwargs) -> Dict[str, Any]:
        """Create a test campaign."""
        campaign_data = {
            "name": f"E2E Campaign {int(time.time())}",
            "platform": "facebook",
            "status": CampaignStatus.DRAFT,
            "budget": 1000.0,
            "target_audience": "Adults 25-45 interested in marketing",
            "campaign_type": "awareness",
            "workspace_id": workspace_id,
            **kwargs
        }
        
        campaign = CampaignFactory.build(**campaign_data)
        self.db.add(campaign)
        await self.db.commit()
        await self.db.refresh(campaign)
        
        self.created_resources.append(("campaign", campaign.id))
        
        return {
            "id": str(campaign.id),
            "name": campaign.name,
            "platform": campaign.platform,
            "status": campaign.status.value,
            "budget": campaign.budget,
        }
    
    async def create_ghl_contacts(self, workspace_id: str, count: int = 5) -> List[Dict]:
        """Create test GHL contacts."""
        contacts = []
        for i in range(count):
            contact = GHLContactFactory.build(
                workspace_id=workspace_id,
                first_name=f"Test{i}",
                last_name=f"Contact{i}",
                email=f"contact{i}@example.com",
                phone=f"+1555000{i:04d}"
            )
            self.db.add(contact)
            contacts.append(contact)
        
        await self.db.commit()
        
        for contact in contacts:
            await self.db.refresh(contact)
            self.created_resources.append(("ghl_contact", contact.id))
        
        return [
            {
                "id": str(c.id),
                "ghl_id": c.ghl_id,
                "email": c.email,
                "phone": c.phone,
                "first_name": c.first_name,
                "last_name": c.last_name,
            }
            for c in contacts
        ]
    
    def mock_external_api(self, service_name: str, responses: Dict[str, Any]):
        """Mock external API responses for testing."""
        if service_name not in self.mocked_services:
            self.mocked_services[service_name] = MagicMock()
        
        for method, response in responses.items():
            setattr(self.mocked_services[service_name], method, AsyncMock(return_value=response))
    
    def mock_ai_services(self):
        """Mock AI service responses."""
        ai_responses = {
            "generate_content": {
                "title": "Generated Campaign Title",
                "content": "AI-generated marketing content for your campaign...",
                "metadata": {"confidence": 0.95, "tone": "professional"},
            },
            "optimize_campaign": {
                "recommendations": [
                    {"type": "budget", "suggestion": "Increase budget by 15%"},
                    {"type": "targeting", "suggestion": "Expand age range to 22-50"},
                ],
                "predicted_improvement": 0.23,
            },
            "generate_creative": {
                "image_url": "https://example.com/generated-image.jpg",
                "copy_variations": [
                    "Discover amazing results with our solution",
                    "Transform your business today",
                ],
            }
        }
        self.mock_external_api("ai_generator", ai_responses)
    
    def mock_ghl_services(self):
        """Mock GoHighLevel API responses."""
        ghl_responses = {
            "create_contact": {
                "id": "ghl_contact_123",
                "status": "created",
                "contact": {"id": "contact_456", "email": "test@example.com"}
            },
            "send_sms": {
                "id": "message_789",
                "status": "sent",
                "delivery_status": "delivered"
            },
            "create_workflow": {
                "id": "workflow_101",
                "status": "active",
                "name": "Test Workflow"
            },
            "get_analytics": {
                "sent": 100,
                "delivered": 95,
                "opened": 45,
                "clicked": 23,
                "conversion_rate": 0.23
            }
        }
        self.mock_external_api("ghl_service", ghl_responses)
    
    def mock_platform_apis(self):
        """Mock advertising platform APIs."""
        platform_responses = {
            "facebook": {
                "create_campaign": {
                    "id": "fb_campaign_123",
                    "status": "PAUSED",
                    "name": "Test Campaign"
                },
                "get_insights": {
                    "impressions": 10000,
                    "clicks": 250,
                    "spend": 500.0,
                    "ctr": 2.5,
                    "cpc": 2.0
                }
            },
            "google": {
                "create_campaign": {
                    "resourceName": "customers/123/campaigns/456",
                    "id": "456",
                    "status": "PAUSED"
                },
                "get_performance": {
                    "impressions": 8000,
                    "clicks": 320,
                    "cost_micros": 640000000,
                    "ctr": 4.0
                }
            }
        }
        
        for platform, responses in platform_responses.items():
            self.mock_external_api(f"{platform}_ads", responses)
    
    async def wait_for_async_task(self, task_id: str, timeout: int = 30) -> Dict[str, Any]:
        """Wait for an async task to complete."""
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            # Check task status via API
            response = self.client.get(f"/api/v1/tasks/{task_id}")
            if response.status_code == 200:
                task_data = response.json()
                if task_data.get("status") in ["completed", "failed"]:
                    return task_data
            
            await asyncio.sleep(1)
        
        raise TimeoutError(f"Task {task_id} did not complete within {timeout} seconds")
    
    async def verify_campaign_metrics(self, campaign_id: str, expected_metrics: Dict) -> bool:
        """Verify campaign metrics match expected values."""
        response = self.client.get(f"/api/v1/campaigns/{campaign_id}/analytics")
        assert response.status_code == 200
        
        metrics = response.json()
        for key, expected_value in expected_metrics.items():
            actual_value = metrics.get(key)
            if isinstance(expected_value, (int, float)):
                assert abs(actual_value - expected_value) < 0.1, f"{key}: expected {expected_value}, got {actual_value}"
            else:
                assert actual_value == expected_value, f"{key}: expected {expected_value}, got {actual_value}"
        
        return True
    
    async def simulate_user_interactions(self, campaign_id: str, interactions: List[Dict]):
        """Simulate user interactions with campaign content."""
        for interaction in interactions:
            interaction_data = {
                "campaign_id": campaign_id,
                "interaction_type": interaction["type"],
                "timestamp": datetime.utcnow().isoformat(),
                "metadata": interaction.get("metadata", {}),
            }
            
            response = self.client.post("/api/v1/analytics/interactions", json=interaction_data)
            assert response.status_code in [200, 201]
    
    async def cleanup(self):
        """Clean up all created resources."""
        # Reverse order to handle dependencies
        for resource_type, resource_id in reversed(self.created_resources):
            try:
                if resource_type == "user":
                    stmt = select(User).where(User.id == resource_id)
                    result = await self.db.execute(stmt)
                    user = result.scalar_one_or_none()
                    if user:
                        await self.db.delete(user)
                
                elif resource_type == "workspace":
                    stmt = select(Workspace).where(Workspace.id == resource_id)
                    result = await self.db.execute(stmt)
                    workspace = result.scalar_one_or_none()
                    if workspace:
                        await self.db.delete(workspace)
                
                elif resource_type == "campaign":
                    stmt = select(Campaign).where(Campaign.id == resource_id)
                    result = await self.db.execute(stmt)
                    campaign = result.scalar_one_or_none()
                    if campaign:
                        await self.db.delete(campaign)
                
                elif resource_type == "ghl_contact":
                    stmt = select(GHLContact).where(GHLContact.id == resource_id)
                    result = await self.db.execute(stmt)
                    contact = result.scalar_one_or_none()
                    if contact:
                        await self.db.delete(contact)
                
            except Exception as e:
                print(f"Warning: Failed to cleanup {resource_type} {resource_id}: {e}")
        
        await self.db.commit()
        self.created_resources.clear()


class E2EScenarioRunner:
    """Runner for complex E2E scenarios."""
    
    def __init__(self, helper: E2ETestHelper):
        self.helper = helper
        self.scenario_data = {}
    
    async def run_user_onboarding_scenario(self) -> Dict[str, Any]:
        """Complete user onboarding to first campaign."""
        scenario = {
            "name": "user_onboarding",
            "steps": [],
            "duration": 0,
            "status": "running"
        }
        
        start_time = time.time()
        
        try:
            # Step 1: User registration
            user = await self.helper.create_test_user(
                full_name="New Marketing Manager",
                email="new.manager@example.com"
            )
            scenario["steps"].append({
                "step": "user_registration",
                "status": "completed",
                "data": {"user_id": user["id"]}
            })
            
            # Step 2: Email verification simulation
            await asyncio.sleep(1)  # Simulate email verification delay
            scenario["steps"].append({
                "step": "email_verification",
                "status": "completed"
            })
            
            # Step 3: Workspace creation
            workspace = await self.helper.create_test_workspace(
                user["id"],
                name="Marketing Agency Workspace"
            )
            scenario["steps"].append({
                "step": "workspace_creation",
                "status": "completed",
                "data": {"workspace_id": workspace["id"]}
            })
            
            # Step 4: Platform integration setup
            token, _ = await self.helper.create_authenticated_client({
                "email": "new.manager@example.com",
                "password": "TestPassword123!"
            })
            
            headers = {"Authorization": f"Bearer {token}"}
            
            # Simulate connecting Facebook Ads
            integration_data = {
                "platform": "facebook",
                "credentials": {
                    "access_token": "mock_fb_token",
                    "ad_account_id": "act_123456789"
                }
            }
            
            response = self.helper.client.post(
                "/api/v1/integrations/connect",
                json=integration_data,
                headers=headers
            )
            assert response.status_code == 200
            
            scenario["steps"].append({
                "step": "platform_integration",
                "status": "completed",
                "data": {"platform": "facebook"}
            })
            
            # Step 5: First campaign creation
            campaign_data = {
                "name": "Welcome Campaign",
                "platform": "facebook",
                "budget": 500.0,
                "target_audience": "Business owners interested in marketing",
                "campaign_type": "awareness"
            }
            
            response = self.helper.client.post(
                "/api/v1/campaigns",
                json=campaign_data,
                headers=headers
            )
            assert response.status_code == 201
            
            campaign = response.json()
            scenario["steps"].append({
                "step": "first_campaign_creation",
                "status": "completed",
                "data": {"campaign_id": campaign["id"]}
            })
            
            scenario["status"] = "completed"
            scenario["duration"] = time.time() - start_time
            
            return scenario
            
        except Exception as e:
            scenario["status"] = "failed"
            scenario["error"] = str(e)
            scenario["duration"] = time.time() - start_time
            raise
    
    async def run_campaign_lifecycle_scenario(self, workspace_id: str) -> Dict[str, Any]:
        """Complete campaign lifecycle from creation to optimization."""
        scenario = {
            "name": "campaign_lifecycle",
            "steps": [],
            "duration": 0,
            "status": "running"
        }
        
        start_time = time.time()
        
        try:
            # Mock external services
            self.helper.mock_ai_services()
            self.helper.mock_platform_apis()
            
            token, user = await self.helper.create_authenticated_client()
            headers = {"Authorization": f"Bearer {token}"}
            
            # Step 1: AI-powered campaign creation
            ai_campaign_request = {
                "business_info": {
                    "industry": "SaaS",
                    "target_market": "Small businesses",
                    "unique_value_prop": "Automated marketing solutions"
                },
                "campaign_goal": "Lead generation",
                "budget": 2000.0,
                "duration_days": 30
            }
            
            response = self.helper.client.post(
                "/api/v1/ai/create-campaign",
                json=ai_campaign_request,
                headers=headers
            )
            assert response.status_code == 200
            
            campaign_data = response.json()
            campaign_id = campaign_data["campaign"]["id"]
            
            scenario["steps"].append({
                "step": "ai_campaign_creation",
                "status": "completed",
                "data": {"campaign_id": campaign_id}
            })
            
            # Step 2: Content generation
            content_request = {
                "campaign_id": campaign_id,
                "content_type": "ad_creative",
                "variations": 3,
                "tone": "professional"
            }
            
            response = self.helper.client.post(
                "/api/v1/ai/generate-content",
                json=content_request,
                headers=headers
            )
            assert response.status_code == 200
            
            scenario["steps"].append({
                "step": "content_generation",
                "status": "completed"
            })
            
            # Step 3: Campaign launch
            response = self.helper.client.post(
                f"/api/v1/campaigns/{campaign_id}/launch",
                headers=headers
            )
            assert response.status_code == 200
            
            scenario["steps"].append({
                "step": "campaign_launch",
                "status": "completed"
            })
            
            # Step 4: Simulate performance data
            await self.helper.simulate_user_interactions(campaign_id, [
                {"type": "impression", "metadata": {"placement": "feed"}},
                {"type": "click", "metadata": {"creative_id": "cr_1"}},
                {"type": "conversion", "metadata": {"value": 50.0}},
            ])
            
            # Step 5: Performance monitoring
            response = self.helper.client.get(
                f"/api/v1/campaigns/{campaign_id}/analytics",
                headers=headers
            )
            assert response.status_code == 200
            
            scenario["steps"].append({
                "step": "performance_monitoring",
                "status": "completed"
            })
            
            # Step 6: AI optimization
            response = self.helper.client.post(
                f"/api/v1/campaigns/{campaign_id}/optimize",
                headers=headers
            )
            assert response.status_code == 200
            
            scenario["steps"].append({
                "step": "ai_optimization",
                "status": "completed"
            })
            
            scenario["status"] = "completed"
            scenario["duration"] = time.time() - start_time
            
            return scenario
            
        except Exception as e:
            scenario["status"] = "failed"
            scenario["error"] = str(e)
            scenario["duration"] = time.time() - start_time
            raise


@pytest.fixture
async def e2e_helper(test_client, db_session):
    """Provide E2E test helper."""
    helper = E2ETestHelper(test_client, db_session)
    yield helper
    await helper.cleanup()


@pytest.fixture
async def scenario_runner(e2e_helper):
    """Provide E2E scenario runner."""
    return E2EScenarioRunner(e2e_helper)