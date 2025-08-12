"""
GoHighLevel Integration Tests
Comprehensive test suite for GHL CRM functionality
"""

import pytest
import pytest_asyncio
from unittest.mock import Mock, patch, AsyncMock
from datetime import datetime
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from models.ghl_integration import (
    GHLCampaign, GHLContact, GHLMessage,
    CampaignStatus, MessageStatus
)
from services.ghl_service import GHLService
from services.ghl_email_service import GHLEmailService
from schemas.ghl import (
    GHLCampaignCreate, GHLContactResponse,
    GHLMessageSend, GHLEmailCampaignCreate
)


class TestGHLAPI:
    """Test GoHighLevel API endpoints."""
    
    @pytest.mark.asyncio
    async def test_create_ghl_campaign(
        self,
        authenticated_client: AsyncClient,
        test_workspace,
        sample_ghl_campaign_data
    ):
        """Test creating a GHL campaign."""
        with patch('httpx.AsyncClient.post') as mock_post:
            mock_post.return_value = Mock(
                status_code=201,
                json=lambda: {"id": "ghl_workflow_123", "status": "active"}
            )
            
            response = await authenticated_client.post(
                "/api/v1/ghl/campaigns",
                json=sample_ghl_campaign_data
            )
            
            assert response.status_code == 200
            data = response.json()
            assert "id" in data
            assert data["name"] == sample_ghl_campaign_data["name"]
    
    @pytest.mark.asyncio
    async def test_sync_ghl_contacts(
        self,
        authenticated_client: AsyncClient,
        test_workspace
    ):
        """Test syncing contacts from GHL."""
        with patch('httpx.AsyncClient.get') as mock_get:
            mock_get.return_value = Mock(
                status_code=200,
                json=lambda: {
                    "contacts": [
                        {
                            "id": "contact_123",
                            "firstName": "John",
                            "lastName": "Doe",
                            "email": "john@example.com",
                            "phone": "+1234567890"
                        }
                    ],
                    "meta": {"total": 1}
                }
            )
            
            response = await authenticated_client.post(
                "/api/v1/ghl/contacts/sync",
                json={"tags": ["new_lead"]}
            )
            
            assert response.status_code == 200
            data = response.json()
            assert data["synced"] == 1
            assert data["status"] == "success"
    
    @pytest.mark.asyncio
    async def test_send_ghl_message(
        self,
        authenticated_client: AsyncClient,
        test_workspace
    ):
        """Test sending single message via GHL."""
        message_data = {
            "phone_number": "+1234567890",
            "message": "Test message from HODOS",
            "contact_id": "contact_123"
        }
        
        with patch('httpx.AsyncClient.post') as mock_post:
            mock_post.return_value = Mock(
                status_code=200,
                json=lambda: {
                    "messageId": "msg_123",
                    "status": "sent",
                    "dateAdded": "2025-01-11T10:00:00Z"
                }
            )
            
            response = await authenticated_client.post(
                "/api/v1/ghl/messages/send",
                json=message_data
            )
            
            assert response.status_code == 200
            data = response.json()
            assert data["ghl_message_id"] == "msg_123"
            assert data["status"] == "sent"
    
    @pytest.mark.asyncio
    async def test_create_email_campaign(
        self,
        authenticated_client: AsyncClient,
        test_workspace
    ):
        """Test creating email campaign through GHL."""
        email_campaign_data = {
            "name": "Test Email Campaign",
            "message": "Subject: Welcome!\n\nHello {{first_name}}, welcome to our platform.",
            "segment_filters": {
                "from_email": "hello@hodos.marketing",
                "reply_to": "support@hodos.marketing"
            },
            "tags": ["welcome", "email"]
        }
        
        with patch('httpx.AsyncClient.post') as mock_post:
            mock_post.return_value = Mock(
                status_code=201,
                json=lambda: {"id": "campaign_email_123", "type": "email"}
            )
            
            response = await authenticated_client.post(
                "/api/v1/ghl/email-campaigns",
                json=email_campaign_data
            )
            
            assert response.status_code == 200
            data = response.json()
            assert "id" in data
            assert data["settings"]["type"] == "email"
    
    @pytest.mark.asyncio
    async def test_ghl_webhook_handling(
        self,
        authenticated_client: AsyncClient,
        db_session: AsyncSession
    ):
        """Test handling GHL webhooks."""
        webhook_data = {
            "type": "ContactCreate",
            "locationId": "loc_123",
            "contactId": "contact_456",
            "contact": {
                "id": "contact_456",
                "firstName": "Jane",
                "lastName": "Smith",
                "email": "jane@example.com"
            }
        }
        
        response = await authenticated_client.post(
            "/api/v1/ghl/webhook",
            json=webhook_data,
            headers={"X-GHL-Signature": "test_signature"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"


class TestGHLService:
    """Test GHL service layer."""
    
    @pytest.mark.asyncio
    async def test_create_campaign_service(
        self,
        db_session: AsyncSession,
        test_workspace
    ):
        """Test campaign creation at service level."""
        service = GHLService(db_session)
        
        with patch('httpx.AsyncClient.post') as mock_post:
            mock_post.return_value = Mock(
                status_code=201,
                json=lambda: {"id": "workflow_123", "name": "Test Campaign"}
            )
            
            campaign = await service.create_campaign(
                workspace_id=test_workspace.id,
                name="Service Test Campaign",
                message="Test message",
                tags=["test"]
            )
            
            assert campaign.id is not None
            assert campaign.name == "Service Test Campaign"
            assert campaign.ghl_workflow_id == "workflow_123"
    
    @pytest.mark.asyncio
    async def test_sync_contacts_service(
        self,
        db_session: AsyncSession,
        test_workspace
    ):
        """Test contact synchronization."""
        service = GHLService(db_session)
        
        with patch('httpx.AsyncClient.get') as mock_get:
            mock_get.return_value = Mock(
                status_code=200,
                json=lambda: {
                    "contacts": [
                        {
                            "id": "c1",
                            "firstName": "Test",
                            "lastName": "User",
                            "email": "test@example.com",
                            "phone": "+1234567890",
                            "tags": ["lead"],
                            "customField": {"company": "ACME Corp"}
                        }
                    ],
                    "meta": {"total": 1}
                }
            )
            
            result = await service.sync_contacts(
                workspace_id=test_workspace.id,
                tags=["lead"]
            )
            
            assert result["synced"] == 1
            assert result["created"] == 1
            assert result["updated"] == 0
            
            # Check contact was created in DB
            contact = await db_session.execute(
                select(GHLContact).where(GHLContact.ghl_id == "c1")
            )
            contact_obj = contact.scalar_one_or_none()
            assert contact_obj is not None
            assert contact_obj.first_name == "Test"
            assert contact_obj.company == "ACME Corp"
    
    @pytest.mark.asyncio
    async def test_campaign_analytics(
        self,
        db_session: AsyncSession,
        test_workspace
    ):
        """Test getting campaign analytics."""
        # Create test campaign with messages
        campaign = GHLCampaign(
            workspace_id=test_workspace.id,
            name="Analytics Test",
            message="Test",
            total_sent=100,
            total_delivered=95,
            total_replied=10
        )
        db_session.add(campaign)
        await db_session.commit()
        
        service = GHLService(db_session)
        analytics = await service.get_campaign_analytics(
            campaign_id=str(campaign.id)
        )
        
        assert analytics["total_sent"] == 100
        assert analytics["delivery_rate"] == 95.0
        assert analytics["reply_rate"] == 10.0


class TestGHLEmailService:
    """Test GHL email service."""
    
    @pytest.mark.asyncio
    async def test_create_email_campaign(
        self,
        db_session: AsyncSession,
        test_workspace
    ):
        """Test email campaign creation."""
        service = GHLEmailService(db_session)
        
        with patch('httpx.AsyncClient.post') as mock_post:
            mock_post.return_value = Mock(
                status_code=201,
                json=lambda: {"id": "email_campaign_123"}
            )
            
            result = await service.create_email_campaign(
                workspace_id=test_workspace.id,
                name="Email Test",
                subject="Welcome!",
                content="<h1>Welcome</h1><p>Hello {{first_name}}</p>",
                from_email="test@hodos.marketing"
            )
            
            assert result["campaign"] is not None
            assert result["campaign"].settings["type"] == "email"
            assert result["campaign"].settings["subject"] == "Welcome!"
    
    @pytest.mark.asyncio
    async def test_generate_email_content(
        self,
        db_session: AsyncSession,
        mock_openai_response
    ):
        """Test AI email content generation."""
        service = GHLEmailService(db_session)
        
        with patch('openai.AsyncOpenAI') as mock_openai:
            mock_client = AsyncMock()
            mock_response = AsyncMock()
            mock_response.choices = [Mock(
                message=Mock(
                    content='{"subject": "Test Subject", "preview_text": "Preview", "html_content": "<p>Test</p>", "text_content": "Test", "cta_suggestions": ["Learn More"], "subject_variations": ["Subject 1", "Subject 2"]}'
                )
            )]
            mock_client.chat.completions.create.return_value = mock_response
            mock_openai.return_value = mock_client
            
            # Patch the ai_service in the email service
            with patch.object(service, 'client', mock_client):
                content = await service.generate_email_content(
                    business_info={"name": "Test Business"},
                    campaign_goal="Generate leads",
                    target_audience="B2B companies",
                    tone="professional"
                )
                
                assert content["subject"] == "Test Subject"
                assert content["preview_text"] == "Preview"
                assert len(content["cta_suggestions"]) > 0
                assert len(content["subject_variations"]) > 0
    
    @pytest.mark.asyncio
    async def test_optimize_send_time(
        self,
        db_session: AsyncSession,
        test_workspace
    ):
        """Test email send time optimization."""
        # Create test contacts
        contact1 = GHLContact(
            workspace_id=test_workspace.id,
            ghl_id="c1",
            email="user1@example.com",
            first_name="User1"
        )
        contact2 = GHLContact(
            workspace_id=test_workspace.id,
            ghl_id="c2",
            email="user2@example.com",
            first_name="User2"
        )
        db_session.add_all([contact1, contact2])
        await db_session.commit()
        
        service = GHLEmailService(db_session)
        send_times = await service.optimize_send_time(
            contact_ids=["c1", "c2"]
        )
        
        assert "c1" in send_times
        assert "c2" in send_times
        assert isinstance(send_times["c1"], datetime)


class TestGHLAgent:
    """Test GHL CrewAI agents."""
    
    @pytest.mark.asyncio
    async def test_email_campaign_strategy(self, db_session: AsyncSession):
        """Test email campaign strategy generation."""
        from agents.ghl_email_agent import GHLEmailAgent
        
        agent = GHLEmailAgent(db_session)
        
        task = agent.create_campaign_strategy_task(
            business_info={"name": "Test Co", "industry": "SaaS"},
            campaign_objective="Lead nurturing",
            target_audience={"description": "B2B decision makers"},
            budget=1000.0,
            timeline="2 weeks"
        )
        
        assert task.description is not None
        assert "email marketing campaign strategy" in task.description
        assert "Lead nurturing" in task.description
    
    @pytest.mark.asyncio
    @patch('agents.ghl_email_agent.Crew')
    async def test_nurture_sequence_creation(
        self,
        mock_crew,
        db_session: AsyncSession
    ):
        """Test AI nurture sequence creation."""
        from agents.ghl_email_agent import GHLEmailAgent
        
        agent = GHLEmailAgent(db_session)
        
        with patch.object(agent.email_tool, '_arun') as mock_tool:
            mock_tool.return_value = {
                "status": "success",
                "campaign_id": "camp_123"
            }
            
            result = await agent.create_nurture_sequence(
                workspace_id="workspace_123",
                lead_source="Website",
                product_info={"name": "HODOS Platform"},
                sequence_length=5
            )
            
            assert result["status"] == "success"
            assert len(result["sequence_campaigns"]) == 5


@pytest.mark.integration
class TestGHLIntegration:
    """Integration tests for GHL."""
    
    @pytest.mark.asyncio
    async def test_full_campaign_flow(
        self,
        authenticated_client: AsyncClient,
        db_session: AsyncSession,
        test_workspace
    ):
        """Test complete campaign flow from creation to sending."""
        with patch('httpx.AsyncClient') as mock_client:
            # Mock all HTTP calls
            mock_client_instance = AsyncMock()
            mock_client.return_value.__aenter__.return_value = mock_client_instance
            
            # 1. Create campaign
            mock_client_instance.post.return_value = Mock(
                status_code=201,
                json=lambda: {"id": "campaign_123"}
            )
            
            campaign_response = await authenticated_client.post(
                "/api/v1/ghl/campaigns",
                json={
                    "name": "Integration Test",
                    "message": "Test message {{first_name}}",
                    "tags": ["test"]
                }
            )
            
            assert campaign_response.status_code == 200
            campaign_id = campaign_response.json()["id"]
            
            # 2. Sync contacts
            mock_client_instance.get.return_value = Mock(
                status_code=200,
                json=lambda: {
                    "contacts": [{"id": "c1", "firstName": "Test", "email": "test@example.com"}],
                    "meta": {"total": 1}
                }
            )
            
            sync_response = await authenticated_client.post(
                "/api/v1/ghl/contacts/sync"
            )
            
            assert sync_response.status_code == 200
            
            # 3. Send campaign
            mock_client_instance.post.return_value = Mock(
                status_code=200,
                json=lambda: {"sent": 1}
            )
            
            send_response = await authenticated_client.post(
                f"/api/v1/ghl/campaigns/{campaign_id}/send",
                json={"test_mode": True}
            )
            
            assert send_response.status_code == 200
            assert send_response.json()["recipients"] > 0